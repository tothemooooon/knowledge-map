# -*- coding: utf-8 -*-
"""
测试新的关系抽取模式
"""

import sys
import json
from pathlib import Path

# 添加src目录到路径
current_dir = Path(__file__).parent
src_dir = current_dir.parent / "src"
sys.path.append(str(src_dir))

def test_relation_extraction():
    """测试关系抽取功能"""
    from core.knowledge_extractor import UnifiedKnowledgeExtractor

    # 创建抽取器实例
    extractor = UnifiedKnowledgeExtractor()

    # 测试文本，涵盖多种关系类型
    test_texts = [
        # 定义关系
        "货币是指充当一般等价物的特殊商品，具有价值尺度、流通手段、贮藏手段等职能。",

        # 包含关系
        "金融机构包括中央银行、商业银行、投资银行、保险公司和基金公司等。",

        # 影响关系
        "利率上升会影响债券价格，导致债券价格下跌。",

        # 数量关系
        "通货膨胀率增加2%，导致实际利率下降1.5%。",

        # 风险关系
        "股票投资存在市场风险，投资者面临价格波动风险。",

        # 收益关系
        "债券的收益率为5%，持有期收益率为4.8%。",

        # 成本关系
        "发行股票的成本包括承销费用、律师费用和审计费用。",

        # 政策关系
        "央行政策规定法定存款准备金率为8%，商业银行必须遵守。",

        # 公司金融关系
        "公司资本结构包含股权融资和债权融资，股权比例为60%，债权比例为40%。",
        "项目投资的净现值NPV为100万元，内部收益率IRR为15%，超过资本成本10%。",
        "企业估值使用DCF方法，市盈率P/E为20倍，企业价值EV/EBITDA为8倍。",

        # 比较关系
        "优先股比普通股具有优先分配权，但流动性低于普通股。",

        # 条件关系
        "如果利率上升，则债券价格下跌；当经济衰退时，央行可能降息。",

        # 时间关系
        "投资初期风险较高，后期收益稳定，长期投资回报率优于短期投资。"
    ]

    print("测试22种关系抽取模式")
    print("=" * 60)

    all_relations = []
    total_extracted = 0

    for i, text in enumerate(test_texts, 1):
        print(f"\n测试文本 {i}:")
        print(f"   {text}")

        # 抽取关系
        relations = extractor._extract_relations(text, i, "test.pptx", "货币金融学")
        total_extracted += len(relations)

        print(f"   抽取到 {len(relations)} 个关系:")

        for j, relation in enumerate(relations, 1):
            print(f"     {j}. {relation.subject} -> {relation.predicate} -> {relation.object}")
            print(f"        类型: {relation.predicate}, 置信度: {relation.confidence:.2f}")

            # 收集关系类型统计
            all_relations.append(relation.predicate)

    # 统计关系类型
    print(f"\n关系抽取统计:")
    print(f"   总计抽取关系: {total_extracted} 个")

    relation_stats = {}
    for rel_type in all_relations:
        relation_stats[rel_type] = relation_stats.get(rel_type, 0) + 1

    print(f"   关系类型分布:")
    for rel_type, count in sorted(relation_stats.items(), key=lambda x: x[1], reverse=True):
        print(f"     {rel_type}: {count} 个")

    # 测试关系模式覆盖度
    pattern_types = list(extractor.relation_patterns.keys())
    extracted_types = set(relation_stats.keys())
    coverage = len(extracted_types) / len(pattern_types) * 100

    print(f"\n模式覆盖度分析:")
    print(f"   定义的关系模式类型: {len(pattern_types)} 种")
    print(f"   成功抽取的关系类型: {len(extracted_types)} 种")
    print(f"   覆盖率: {coverage:.1f}%")

    if coverage < 50:
        print(f"   警告: 覆盖率较低，可能需要优化测试文本或调整模式")
    else:
        print(f"   成功: 覆盖率良好，关系抽取模式工作正常")

    print(f"\n详细关系模式:")
    for i, (pattern_type, patterns) in enumerate(extractor.relation_patterns.items(), 1):
        used_in_extraction = pattern_type in extracted_types
        status = "OK" if used_in_extraction else "XX"
        print(f"   {i:2d}. [{status}] {pattern_type}: {len(patterns)} 个模式")

    return total_extracted, len(extracted_types), coverage

def test_entity_extraction():
    """测试实体抽取功能"""
    from core.knowledge_extractor import UnifiedKnowledgeExtractor

    extractor = UnifiedKnowledgeExtractor()

    # 测试金融专业术语抽取
    test_text = """
    货币政策和财政政策是宏观经济调控的两大工具。中央银行通过调整存款准备金率、
    再贴现率和公开市场操作来影响货币供给量。商业银行通过吸收存款、发放贷款
    参与货币创造过程。利率是资金的价格，汇率是两国货币的兑换比率。

    公司融资包括股权融资和债权融资。股权融资通过发行股票实现，债权融资通过
    发行债券或银行贷款实现。项目投资评估主要使用净现值NPV、内部收益率IRR和
    投资回收期等指标。
    """

    print(f"\n测试实体抽取功能")
    print(f"=" * 60)
    print(f"测试文本:")
    print(f"{test_text}")

    # 从不同学科角度抽取实体
    for subject in ["货币金融学", "公司金融", "通用"]:
        entities = extractor._extract_entities(test_text, 1, "test.pptx", subject)

        print(f"\n{subject} 视角下的实体:")
        print(f"   抽取到 {len(entities)} 个实体")

        # 按类别分组显示
        entity_categories = {}
        for entity in entities:
            category = entity.category
            if category not in entity_categories:
                entity_categories[category] = []
            entity_categories[category].append(entity)

        for category, ents in entity_categories.items():
            print(f"     {category} ({len(ents)} 个):")
            for entity in ents[:5]:  # 只显示前5个
                print(f"       - {entity.name} (置信度: {entity.confidence:.2f})")
            if len(ents) > 5:
                print(f"       ... 还有 {len(ents) - 5} 个实体")

    return len(entities)

def main():
    """主测试函数"""
    print("金融知识抽取系统测试")
    print(f"测试新的22种关系抽取模式和2000+金融词典")
    print(f"=" * 80)

    try:
        # 测试关系抽取
        relation_count, type_count, coverage = test_relation_extraction()

        # 测试实体抽取
        entity_count = test_entity_extraction()

        # 总结报告
        print(f"\n" + "=" * 80)
        print(f"测试总结报告")
        print(f"=" * 80)

        print(f"关系抽取: {relation_count} 个关系，覆盖 {type_count} 种类型，覆盖率 {coverage:.1f}%")
        print(f"实体抽取: {entity_count} 个实体")

        if coverage >= 60 and relation_count >= 10:
            print(f"测试成功！关系抽取模式工作良好")
            print(f"系统能够有效识别金融概念之间的复杂语义关系")
        elif coverage >= 40 and relation_count >= 5:
            print(f"测试基本成功，关系抽取功能正常")
            print(f"建议进一步优化模式以提高覆盖率")
        else:
            print(f"测试结果需要改进")
            print(f"建议检查关系模式设计和词典集成")

        print(f"\n下一步建议:")
        print(f"1. 重新运行数据处理脚本以应用新的关系抽取模式")
        print(f"2. 检查知识图谱质量改进情况")
        print(f"3. 继续改进实体描述提取算法")

        return coverage >= 40

    except Exception as e:
        print(f"测试过程中发生错误: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)