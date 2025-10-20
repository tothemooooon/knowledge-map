# -*- coding: utf-8 -*-
"""
知识抽取脚本
"""

import os
import sys
from pathlib import Path

# 添加src目录到Python路径
current_dir = Path(__file__).parent
src_dir = current_dir.parent / "src"
sys.path.append(str(src_dir))

from knowledge_extraction.knowledge_extractor import MonetaryFinanceKnowledgeExtractor


def extract_knowledge():
    """抽取货币金融学知识"""
    extractor = MonetaryFinanceKnowledgeExtractor()

    # 处理解析后的文档
    parsed_data_dir = current_dir.parent / "data" / "processed"
    output_path = current_dir.parent / "data" / "graph" / "monetary_finance_knowledge_graph.json"

    # 确保输出目录存在
    output_path.parent.mkdir(parents=True, exist_ok=True)

    try:
        print("开始抽取货币金融学知识...")

        # 检查输入目录是否存在
        if not parsed_data_dir.exists():
            print(f"错误: 输入目录不存在 {parsed_data_dir}")
            return

        # 查找解析后的JSON文件
        json_files = list(parsed_data_dir.glob("*_parsed.json"))
        if not json_files:
            print(f"错误: 在 {parsed_data_dir} 中未找到解析后的JSON文件")
            return

        print(f"找到 {len(json_files)} 个解析文件")
        for json_file in json_files:
            print(f"  - {json_file.name}")

        knowledge_data = extractor.process_parsed_documents(str(parsed_data_dir))

        # 显示统计信息
        stats = knowledge_data["statistics"]
        print(f"\n知识抽取完成!")
        print(f"处理文件数: {stats['processed_files']}")
        print(f"实体数量: {stats['total_entities']}")
        print(f"关系数量: {stats['total_relations']}")
        print(f"层次关系数量: {stats['total_hierarchies']}")

        print(f"\n实体类别分布:")
        for category, count in stats['entity_categories'].items():
            print(f"  {category}: {count}")

        # 保存知识图谱
        extractor.save_knowledge_graph(knowledge_data, str(output_path))

        # 显示部分实体和关系
        print(f"\n主要实体示例:")
        for entity in knowledge_data["entities"][:10]:
            print(f"  - {entity['name']} ({entity['category']}) - 置信度: {entity['confidence']:.2f}")

        print(f"\n主要关系示例:")
        for relation in knowledge_data["relations"][:10]:
            print(f"  - {relation['subject']} -> {relation['predicate']} -> {relation['object']}")

        print(f"\n概念层次示例:")
        for hierarchy in knowledge_data["hierarchies"][:10]:
            print(f"  - {hierarchy['parent']} -> {hierarchy['relation_type']} -> {hierarchy['child']}")

        return knowledge_data

    except Exception as e:
        print(f"知识抽取失败: {str(e)}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    extract_knowledge()