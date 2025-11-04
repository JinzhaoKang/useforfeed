#!/usr/bin/env python3
"""
检查数据库中的模型设置
"""

import asyncio
import logging
import sys
import os
import motor.motor_asyncio

# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

async def check_database_model_settings():
    """检查数据库中的模型设置"""
    try:
        # 直接连接MongoDB
        client = motor.motor_asyncio.AsyncIOMotorClient("mongodb://localhost:27017")
        db = client.feedback_analysis
        
        # 检查数据库连接
        await client.admin.command('ping')
        logger.info("✅ MongoDB连接成功")
        
        # 查询设置集合
        settings_collection = db.settings
        settings_doc = await settings_collection.find_one({"_id": "global"})
        
        if settings_doc:
            logger.info("✅ 找到全局设置文档")
            
            # 检查LLM设置
            if "settings" in settings_doc:
                settings = settings_doc["settings"]
                if "analysis" in settings and "llm" in settings["analysis"]:
                    llm_settings = settings["analysis"]["llm"]
                    
                    logger.info("数据库中的LLM设置:")
                    logger.info(f"  - 启用状态: {llm_settings.get('enabled', 'N/A')}")
                    logger.info(f"  - 模型名称: {llm_settings.get('model', 'N/A')}")
                    logger.info(f"  - 温度: {llm_settings.get('temperature', 'N/A')}")
                    logger.info(f"  - 最大Token: {llm_settings.get('maxTokens', 'N/A')}")
                    logger.info(f"  - API Key: {llm_settings.get('apiKey', 'N/A')[:20]}..." if llm_settings.get('apiKey') else "未设置")
                    logger.info(f"  - Base URL: {llm_settings.get('base_url', 'N/A')}")
                    logger.info(f"  - Theturbo API Key: {llm_settings.get('theturbo_api_key', 'N/A')[:20]}..." if llm_settings.get('theturbo_api_key') else "未设置")
                    logger.info(f"  - Theturbo Base URL: {llm_settings.get('theturbo_base_url', 'N/A')}")
                    
                    # 验证模型名称
                    current_model = llm_settings.get('model', '')
                    expected_model = "gemini-2.5-flash-lite-preview-06-17"
                    
                    if current_model == expected_model:
                        logger.info(f"✅ 模型名称正确: {current_model}")
                    elif current_model:
                        logger.warning(f"⚠️ 当前模型: {current_model}, 期望: {expected_model}")
                        
                        # 更新模型名称
                        update_result = await settings_collection.update_one(
                            {"_id": "global"},
                            {"$set": {"settings.analysis.llm.model": expected_model}}
                        )
                        
                        if update_result.modified_count > 0:
                            logger.info(f"✅ 已更新模型名称为: {expected_model}")
                        else:
                            logger.warning("⚠️ 模型名称更新失败")
                    else:
                        logger.warning("⚠️ 未找到模型名称配置")
                        
                        # 设置模型名称
                        update_result = await settings_collection.update_one(
                            {"_id": "global"},
                            {"$set": {"settings.analysis.llm.model": expected_model}}
                        )
                        
                        if update_result.modified_count > 0:
                            logger.info(f"✅ 已设置模型名称为: {expected_model}")
                        else:
                            logger.warning("⚠️ 模型名称设置失败")
                else:
                    logger.warning("⚠️ 未找到LLM设置")
            else:
                logger.warning("⚠️ 未找到settings字段")
        else:
            logger.warning("⚠️ 未找到全局设置文档")
            
            # 创建默认设置
            default_settings = {
                "_id": "global",
                "settings": {
                    "system": {
                        "systemName": "用户反馈分析系统",
                        "description": "基于AI的用户反馈智能分析平台",
                        "timezone": "Asia/Shanghai",
                        "language": "zh-CN",
                        "dataRetentionDays": 365,
                        "database": {
                            "host": "localhost",
                            "port": 27017
                        }
                    },
                    "analysis": {
                        "enabled": True,
                        "threshold": 0.7,
                        "llm": {
                            "enabled": True,
                            "model": "gemini-2.5-flash-lite-preview-06-17",
                            "apiKey": "sk-iDcLuIYX3aRWWuIMBvjfH62w3Aqdz7NvrtIVdrAMpmAF0IiI",
                            "base_url": "https://gateway.theturbo.ai/v1",
                            "temperature": 0.3,
                            "maxTokens": 2000,
                            "theturbo_api_key": "sk-iDcLuIYX3aRWWuIMBvjfH62w3Aqdz7NvrtIVdrAMpmAF0IiI",
                            "theturbo_base_url": "https://gateway.theturbo.ai/v1"
                        }
                    }
                }
            }
            
            await settings_collection.insert_one(default_settings)
            logger.info("✅ 已创建默认设置文档")
        
        await client.close()
        logger.info("✅ 数据库设置检查完成")
        
    except Exception as e:
        logger.error(f"❌ 检查失败: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(check_database_model_settings()) 