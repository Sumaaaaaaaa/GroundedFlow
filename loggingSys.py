import logging

def logger_config(log_path, logging_name):
    # 获取logger对象
    logger = logging.getLogger(logging_name)
    # 设置日志级别
    logger.setLevel(level=logging.DEBUG)
    
    # # 创建文件处理器并设置日志级别
    # handler = logging.FileHandler(log_path, encoding='UTF-8')
    # handler.setLevel(logging.INFO)
    
    # 设置日志格式
    formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    # handler.setFormatter(formatter)
    
    # 创建控制台处理器
    console = logging.StreamHandler()
    console.setLevel(logging.DEBUG)
    console.setFormatter(formatter)
    
    # 为logger添加处理器
    # logger.addHandler(handler)
    logger.addHandler(console)
    
    return logger

logger =logger_config("","log")

def ModuleDebugMessage(message, className, fucntionName = None):
    if (fucntionName is None):
        logger.debug(f"<<{className}>>\t{message}")
        return
    logger.debug(f"<<{className}>>\t<{fucntionName}>\t{message}")
    return