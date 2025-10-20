# -*- coding: utf-8 -*-
"""
简化的PPT解析脚本
"""

import os
import sys
from pathlib import Path
import json

# 添加src目录到Python路径
current_dir = Path(__file__).parent
src_dir = current_dir.parent / "src"
sys.path.append(str(src_dir))

from document_parser.ppt_parser import MonetaryFinancePPTParser


def parse_all_ppts():
    """解析所有PPT文件"""
    parser = MonetaryFinancePPTParser()

    # 源文件目录和输出目录
    source_dir = current_dir.parent.parent / "货币金融学"
    output_dir = current_dir.parent / "data" / "processed"

    # 确保输出目录存在
    output_dir.mkdir(parents=True, exist_ok=True)

    # 查找所有PPTX文件
    ppt_files = list(source_dir.glob("*.pptx"))
    ppt_files = [f for f in ppt_files if not f.name.startswith("~$")]

    print(f"找到 {len(ppt_files)} 个PPT文件")

    successful = 0
    total_concepts = 0
    total_slides = 0

    for ppt_file in ppt_files:
        try:
            print(f"正在解析: {ppt_file.name}")

            # 解析PPT
            document = parser.parse_ppt(str(ppt_file))

            # 保存结果
            output_filename = f"{ppt_file.stem}_parsed.json"
            output_path = output_dir / output_filename
            parser.save_parsed_data(document, str(output_path))

            # 统计
            concepts = parser.extract_key_concepts(document)
            successful += 1
            total_concepts += len(concepts)
            total_slides += document.total_slides

            print(f"  解析成功: {document.total_slides}页, {len(concepts)}个概念")

        except Exception as e:
            print(f"  解析失败: {str(e)}")

    print(f"\n解析完成!")
    print(f"成功: {successful}/{len(ppt_files)} 个文件")
    print(f"总页数: {total_slides}")
    print(f"总概念数: {total_concepts}")
    print(f"输出目录: {output_dir}")

    return successful, total_slides, total_concepts


if __name__ == "__main__":
    parse_all_ppts()