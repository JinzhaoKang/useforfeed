#!/usr/bin/env python3
"""
演示数据过滤逻辑
"""
import sys
import os

# 添加backend路径到Python路径
sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))

from app.services.data_ingestion.preprocessor import FeedbackPreprocessor


def test_filter_examples():
    """测试各种过滤场景"""
    preprocessor = FeedbackPreprocessor()
    
    # 测试数据 - 模拟真实的低质量数据
    test_cases = [
        {
            "name": "正常高质量数据",
            "content": "这个应用界面设计很不错，但是有时候会卡顿，希望能优化一下性能。总体来说还是很满意的。",
            "expected": "通过"
        },
        {
            "name": "内容过短",
            "content": "好",
            "expected": "过滤 (长度 < 5)"
        },
        {
            "name": "空内容",
            "content": "",
            "expected": "过滤 (内容为空)"
        },
        {
            "name": "只有空格",
            "content": "   ",
            "expected": "过滤 (只有空格)"
        },
        {
            "name": "内容太短但有意义",
            "content": "垃圾",
            "expected": "过滤 (长度 < 5)"
        },
        {
            "name": "只有符号",
            "content": "!!!???",
            "expected": "过滤 (无字母)"
        },
        {
            "name": "重复字符",
            "content": "哈哈哈哈哈哈哈哈哈哈哈哈哈这个应用真的很搞笑",
            "expected": "过滤 (重复字符)"
        },
        {
            "name": "全大写英文",
            "content": "THIS APP IS TOTALLY GARBAGE AND I HATE IT SO MUCH",
            "expected": "过滤 (全大写)"
        },
        {
            "name": "短内容但质量低",
            "content": "不好用不好用",
            "expected": "过滤或通过 (边界情况)"
        },
        {
            "name": "HTML内容",
            "content": "<p>这个应用<strong>真的很好用</strong></p>",
            "expected": "通过 (HTML会被清理)"
        }
    ]
    
    print("🔍 数据过滤演示\n")
    print("过滤标准:")
    print("1. 内容长度 >= 5 字符")
    print("2. 质量评分 >= 0.1")
    print("   - 长度评分: <10字符(*0.3), <20字符(*0.6), >2000字符(*0.8)")
    print("   - 必须包含字母 (中文/英文)")
    print("   - 不能有连续6个相同字符")
    print("   - 不能全大写(长度>20)")
    print("\n" + "="*80 + "\n")
    
    for i, case in enumerate(test_cases, 1):
        print(f"【测试 {i}】{case['name']}")
        print(f"原始内容: 「{case['content']}」")
        print(f"内容长度: {len(case['content'])}")
        
        # 检查基础长度条件
        if not case['content'] or len(case['content'].strip()) < 5:
            print("🚫 过滤原因: 内容为空或长度 < 5 字符")
            print(f"预期结果: {case['expected']}")
            print("-" * 60)
            continue
        
        # 进行预处理
        try:
            result = preprocessor.preprocess_feedback(case['content'])
            processed_text = result['processed_text']
            quality_score = result['quality_score']
            processing_steps = result['processing_steps']
            
            print(f"处理后内容: 「{processed_text}」")
            print(f"质量评分: {quality_score:.3f}")
            print(f"处理步骤: {processing_steps}")
            
            # 判断是否通过
            if quality_score >= 0.1:
                print("✅ 结果: 通过过滤，将被保存")
            else:
                print("🚫 结果: 被过滤，质量评分过低")
                
            print(f"预期结果: {case['expected']}")
            
        except Exception as e:
            print(f"🚫 处理异常: {e}")
            
        print("-" * 60)


if __name__ == "__main__":
    test_filter_examples() 