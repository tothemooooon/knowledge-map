# -*- coding: utf-8 -*-
"""
简单关系抽取模式测试
"""

import sys
import json
from pathlib import Path

# 添加src目录到路径
current_dir = Path(__file__).parent
src_dir = current_dir.parent / "src"
sys.path.append(str(src_dir))

def test_simple_patterns():
    """测试关系抽取功能"""
    try:
        from core.knowledge_extractor import UnifiedKnowledgeExtractor

        # 创建抽取器实例
        extractor = UnifiedKnowledgeExtractor()

        # 简单测试文本
        test_texts = [
            "货币是指充当一般等价物的特殊商品。",
            "金融机构包括中央银行、商业银行、投资银行。",
            "利率上升会影响债券价格。",
            "股票投资存在市场风险。",
            "债券的收益率为5%。"
        ]

        print("测试关系抽取模式")
        print("=" * 50)

        total_relations = 0
        relation_types = set()

        for i, text in enumerate(test_texts, 1):
            print(f"\n测试 {i}: {text}")

            # 抽取关系
            relations = extractor._extract_relations(text, i, "test.pptx", "货币金融学")
            total_relations += len(relations)

            print(f"抽取到 {len(relations)} 个关系:")
            for j, relation in enumerate(relations, 1):
                print(f"  {j}. {relation.subject} -> {relation.predicate} -> {relation.object}")
                relation_types.add(relation.predicate)

        print(f"\n总计: {total_relations} 个关系")
        print(f"关系类型: {len(relation_types)} 种")
        for rel_type in relation_types:
            print(f"  - {rel_type}")

        # 显示模式数量
        pattern_count = sum(len(patterns) for patterns in extractor.relation_patterns.values())
        print(f"\n定义的关系模式: {len(extractor.relation_patterns)} 大类，{pattern_count} 个具体模式")

        return total_relations

    except Exception as e:
        print(f"错误: {str(e)}")
        return 0

def main():
    """主函数"""
    print("金融知识抽取系统测试")
    print("=" * 50)

    try:
        relation_count = test_simple_patterns()

        if relation_count > 0:
            print(f"\n测试成功！抽取到 {relation_count} 个关系")
            print("新的关系抽取模式工作正常")
        else:
            print("\n测试失败，没有抽取到关系")

        return relation_count > 0

    except Exception as e:
        print(f"测试过程中发生错误: {str(e)}")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)