import time
import sys
import os 
import gc
from multiprocessing import Queue
import signal
import atexit
from platform import system
from config_server import ServerConfig as Config
from config_server import ParaformerArgs, ModelPaths, SenseVoiceArgs, FunASRNanoGGUFArgs, Qwen3ASRGGUFArgs
from util.server.server_cosmic import console
from util.server.server_recognize import recognize
from util.fun_asr_gguf import create_asr_engine as create_fun_asr_engine
from util.qwen_asr_gguf import create_asr_engine as create_qwen_asr_engine
from util.tools.empty_working_set import empty_current_working_set
from util.server.gpu_monitor import GPUMemoryMonitor

from . import logger

# 全局变量，用于跟踪资源状态
_resources_initialized = False
_active_recognizer = None
_active_punc_model = None
_active_model_type = None


def _cleanup_model_runtime(recognizer, punc_model, model_type: str | None) -> None:
    """释放当前识别模型占用的资源。"""
    if recognizer is not None and hasattr(recognizer, 'cleanup'):
        try:
            recognizer.cleanup()
        except Exception as exc:
            logger.warning(f"清理模型资源时出现异常 ({model_type}): {exc}")

    del recognizer
    del punc_model
    gc.collect()


def _build_fun_asr_args(force_cpu: bool = False) -> dict:
    args = {
        key: value
        for key, value in FunASRNanoGGUFArgs.__dict__.items()
        if not key.startswith('_')
    }
    if force_cpu:
        args['dml_enable'] = False
        args['vulkan_enable'] = False
    return args


def _load_recognizer(model_type: str):
    """按模型类型加载识别器和附属资源。"""
    model_type = model_type.lower()
    punc_model = None

    if model_type == 'fun_asr_nano':
        logger.debug("使用 Fun-ASR-Nano 模型")
        recognizer = create_fun_asr_engine(**_build_fun_asr_args())
    elif model_type == 'qwen_asr':
        logger.debug("使用 Qwen-ASR 模型")
        recognizer = create_qwen_asr_engine(
            **{key: value for key, value in Qwen3ASRGGUFArgs.__dict__.items() if not key.startswith('_')}
        )
    elif model_type == 'sensevoice':
        import sherpa_onnx
        logger.debug("使用 SenseVoice 模型")
        recognizer = sherpa_onnx.OfflineRecognizer.from_sense_voice(
            **{key: value for key, value in SenseVoiceArgs.__dict__.items() if not key.startswith('_')}
        )
    elif model_type == 'paraformer':
        import sherpa_onnx
        logger.debug("使用 Paraformer 模型")
        recognizer = sherpa_onnx.OfflineRecognizer.from_paraformer(
            **{key: value for key, value in ParaformerArgs.__dict__.items() if not key.startswith('_')}
        )
        logger.info("开始加载标点模型")
        console.print('[yellow]标点模型载入中', end='\r')
        config = sherpa_onnx.OfflinePunctuationConfig(
            model=sherpa_onnx.OfflinePunctuationModelConfig(
                ct_transformer=ModelPaths.punc_model_dir.as_posix()
            ),
        )
        punc_model = sherpa_onnx.OfflinePunctuation(config)
        console.print(f'[green4]标点模型载入完成 (CT-Transformer)', end='\n\n')
        logger.info("标点模型加载完成")
    else:
        error_msg = f"不支持的模型类型: {model_type}"
        logger.error(error_msg)
        raise ValueError(error_msg)

    return recognizer, punc_model, model_type


def _load_fun_asr_cpu_fallback():
    """加载 CPU/内存版 Fun-ASR-Nano，作为 Qwen 的降级回退。"""
    logger.warning("显存占用超过阈值，切换到 Fun-ASR-Nano CPU 模式")
    console.print('[yellow]显存占用过高，正在切换到 Fun-ASR-Nano CPU 模式[/yellow]')
    recognizer = create_fun_asr_engine(**_build_fun_asr_args(force_cpu=True))
    console.print('[green4]已切换到 Fun-ASR-Nano CPU 模式[/green4]', end='\n\n')
    return recognizer, None, 'fun_asr_nano'


def cleanup_recognizer_resources():
    """清理识别器资源"""
    global _resources_initialized, _active_recognizer, _active_punc_model, _active_model_type

    if not _resources_initialized:
        return

    _cleanup_model_runtime(_active_recognizer, _active_punc_model, _active_model_type)
    _active_recognizer = None
    _active_punc_model = None
    _active_model_type = None
    _resources_initialized = False

    logger.debug("识别子进程资源清理完成")


def signal_handler(signum, frame):
    """
    识别子进程的信号处理器

    优雅地退出识别进程。
    """
    signal_name = signal.Signals(signum).name
    logger.info(f"识别子进程收到信号 {signal_name} ({signum})，准备退出...")

    # 清理资源
    cleanup_recognizer_resources()

    # 退出进程
    logger.debug("识别子进程退出")
    exit(0)





def init_recognizer(queue_in: Queue, queue_out: Queue, sockets_id, stdin_fn):
    global _resources_initialized, _active_recognizer, _active_punc_model, _active_model_type

    logger.info("识别子进程启动")
    logger.debug(f"系统平台: {system()}")
    sys.stdin=os.fdopen(stdin_fn)

    # 注册信号处理器
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    logger.debug("识别子进程信号处理器已注册")

    # 注册 atexit 处理器
    atexit.register(cleanup_recognizer_resources)

    # 导入模块
    with console.status("载入模块中…", spinner="bouncingBall", spinner_style="yellow"):
        import sherpa_onnx
    console.print('[green4]模块加载完成', end='\n\n')
    logger.info("Sherpa-ONNX 模块加载完成")

    gpu_monitor = GPUMemoryMonitor(
        threshold=Config.gpu_vram_fallback_threshold,
        min_interval_seconds=Config.gpu_vram_check_interval,
    )

    # 载入语音模型
    console.print('[yellow]语音模型载入中', end='\r'); t1 = time.time()
    logger.info(f"开始加载语音模型，类型: {Config.model_type}")

    try:
        model_type = Config.model_type.lower()
        recognizer, punc_model, model_type = _load_recognizer(model_type)

        if model_type == 'qwen_asr':
            snapshot = gpu_monitor.snapshot(force=True)
            if snapshot and snapshot.max_ratio >= Config.gpu_vram_fallback_threshold:
                logger.warning(
                    "Qwen-ASR 加载后显存占用超阈值，准备降级: "
                    + "; ".join(snapshot.details)
                )
                _cleanup_model_runtime(recognizer, punc_model, model_type)
                recognizer, punc_model, model_type = _load_fun_asr_cpu_fallback()
    except Exception as e:
        logger.error(f"模型加载失败: {e}", exc_info=True)
        raise

    _active_recognizer = recognizer
    _active_punc_model = punc_model
    _active_model_type = model_type

    console.print(f'[green4]语音模型载入完成 ({model_type})', end='\n\n')
    logger.info(f"语音模型加载完成 ({model_type})，耗时: {time.time() - t1:.2f}s")

    console.print(f'模型加载耗时 {time.time() - t1 :.2f}s', end='\n\n')


    queue_out.put(True)  # 通知主进程加载完了
    logger.info("识别器初始化完成，开始处理任务")

    # 清空物理内存工作集
    if system() == 'Windows':
        empty_current_working_set()

    # 标记资源已初始化
    _resources_initialized = True

    while True:
        # 从队列中获取任务消息
        # 阻塞最多1秒，便于中断退出
        try:
            task = queue_in.get(timeout=1)
        except:
            continue

        # 检查退出信号
        if task is None:
            logger.info("收到退出信号，识别子进程正在停止...")
            break

        if task.socket_id not in sockets_id:    # 检查任务所属的连接是否存活
            logger.debug(f"任务所属连接已断开，跳过处理，任务ID: {task.task_id}")
            continue

        if _active_model_type == 'qwen_asr':
            snapshot = gpu_monitor.snapshot()
            if snapshot and snapshot.max_ratio >= Config.gpu_vram_fallback_threshold:
                logger.warning(
                    "运行中检测到显存占用超过阈值，切换到 Fun-ASR-Nano CPU 模式: "
                    + "; ".join(snapshot.details)
                )
                _cleanup_model_runtime(_active_recognizer, _active_punc_model, _active_model_type)
                _active_recognizer, _active_punc_model, _active_model_type = _load_fun_asr_cpu_fallback()
                if system() == 'Windows':
                    empty_current_working_set()

        result = recognize(_active_recognizer, _active_punc_model, task)   # 执行识别
        queue_out.put(result)      # 返回结果

    # 清理完成
    cleanup_recognizer_resources()
    logger.info("识别子进程已退出")
