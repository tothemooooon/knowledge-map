# -*- coding: utf-8 -*-
"""
批量解析货币金融学PPT文件脚本
"""

import os
import sys
from pathlib import Path

# 添加src目录到Python路径
current_dir = Path(__file__).parent
src_dir = current_dir.parent / "src"
sys.path.append(str(src_dir))

from document_parser.ppt_parser import MonetaryFinancePPTParser


def parse_all_monetary_finance_ppts():
    """解析所有货币金融学PPT文件"""

    # 初始化解析器
    parser = MonetaryFinancePPTParser()

    # 源文件目录和输出目录
    source_dir = current_dir.parent.parent / "货币金融学"
    output_dir = current_dir.parent / "data" / "processed"

    # 确保输出目录存在
    output_dir.mkdir(parents=True, exist_ok=True)

    # 查找所有PPTX文件
    ppt_files = list(source_dir.glob("*.pptx"))

    # 排除临时文件
    ppt_files = [f for f in ppt_files if not f.name.startswith("~$")]

    print(f"找到 {len(ppt_files)} 个PPT文件:")
    for ppt_file in ppt_files:
        print(f"  - {ppt_file.name}")

    print("\n开始解析...")

    successful_parses = 0
    failed_parses = 0

    for ppt_file in ppt_files:
        try:
            print(f"\n正在解析: {ppt_file.name}")

            # 解析PPT
            document = parser.parse_ppt(str(ppt_file))

            # 生成输出文件名
            output_filename = f"{ppt_file.stem}_parsed.json"
            output_path = output_dir / output_filename

            # 保存解析结果
            parser.save_parsed_data(document, str(output_path))

            # 显示解析统计
            print(f"✅ 解析成功:")
            print(f"   - 幻灯片数量: {document.total_slides}")
            print(f"   - 章节: {document.metadata.get('chapter', '未知')}")
            print(f"   - 关键词数量: {len(document.metadata.get('keywords_found', []))}")

            # 提取并显示关键概念
            concepts = parser.extract_key_concepts(document)
            print(f"   - 关键概念数量: {len(concepts)}")

            if concepts:
                print(f"   - 主要概念: {', '.join([c['concept'] for c in concepts[:5]])}")

            successful_parses += 1

        except Exception as e:
            print(f"❌ 解析失败: {str(e)}")
            failed_parses += 1

    print(f"\n🎉 解析完成!")
    print(f"成功解析: {successful_parses} 个文件")
    print(f"解析失败: {failed_parses} 个文件")
    print(f"结果保存在: {output_dir}")

    # 生成汇总报告
    generate_summary_report(output_dir, successful_parses)


def generate_summary_report(output_dir: Path, file_count: int):
    """生成解析汇总报告"""

    report = {
        "解析统计": {
            "总文件数": file_count,
            "解析时间": str(Path.cwd()),
            "输出目录": str(output_dir)
        },
        "文件列表": [],
        "学科领域": "货币金融学",
        "核心概念统计": {}
    }

    # 统计所有解析文件
    all_concepts = set()
    chapter_info = []

    for json_file in output_dir.glob("*_parsed.json"):
        try:
            import json
            with open(json_file, 'r', encoding='utf-8') as f:
                data = json.load(f)

            # 提取文件信息
            file_info = {
                "文件名": data['file_name'],
                "幻灯片数量": data['total_slides'],
                "章节": data['metadata'].get('chapter', '未知'),
                "关键词数量": len(data['metadata'].get('keywords_found', [])),
                "关键概念数量": len(data.get('key_concepts', []))
            }
            chapter_info.append(file_info)

            # 收集所有概念
            for concept in data.get('key_concepts', []):
                all_concepts.add(concept['concept'])

        except Exception as e:
            print(f"处理报告文件失败 {json_file}: {e}")

    report["文件列表"] = chapter_info
    report["核心概念统计"] = {
        "总概念数量": len(all_concepts),
        "主要概念": list(all_concepts)[:20]  # 显示前20个概念
    }

    # 保存汇总报告
    report_path = output_dir / "解析汇总报告.json"
    with open(report_path, 'w', encoding='utf-8') as f:
        import json
        json.dump(report, f, ensure_ascii=False, indent=2)

    print(f"📊 汇总报告已生成: {report_path}")

    # 显示简要统计
    print(f"\n📈 解析统计摘要:")
    print(f"   - 总幻灯片数: {sum(info['幻灯片数量'] for info in chapter_info)}")
    print(f"   - 总关键概念数: {len(all_concepts)}")
    print(f"   - 涵盖章节数: {len(set(info['章节'] for info in chapter_info))}")


if __name__ == "__main__":
    parse_all_monetary_finance_ppts()