# -*- coding: utf-8 -*-
"""
统一数据处理器
支持多学科PPT数据的解析、知识抽取和图构建
"""

import os
import sys
import json
import logging
import time
from pathlib import Path
from typing import List, Dict, Any, Tuple

# 添加src目录到路径
current_dir = Path(__file__).parent
src_dir = current_dir.parent / "src"
sys.path.append(str(src_dir))

from core.parser import UnifiedPPTParser
from core.knowledge_extractor import UnifiedKnowledgeExtractor
from core.graph_builder import UnifiedGraphBuilder

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('data_processing.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class UnifiedDataProcessor:
    """统一数据处理器"""

    def __init__(self):
        self.parser = UnifiedPPTParser()
        self.knowledge_extractor = UnifiedKnowledgeExtractor()
        self.graph_builder = UnifiedGraphBuilder()

        # 数据路径配置
        self.data_paths = {
            "货币金融学": {
                "source_dir": current_dir.parent.parent / "货币金融学",
                "pattern": "*.pptx"
            },
            "公司金融": {
                "source_dir": Path(r"D:\study_resourse\大二上学期\公司金融\ppt\ppt\公司金融学PPT（第三版）"),
                "pattern": "*.pptx"
            }
        }

        # 输出目录
        self.output_dir = current_dir.parent / "data"
        self.processed_dir = self.output_dir / "processed"
        self.knowledge_dir = self.output_dir / "knowledge"
        self.graph_dir = self.output_dir / "graph"

        # 创建输出目录
        self.output_dir.mkdir(exist_ok=True)
        self.processed_dir.mkdir(exist_ok=True)
        self.knowledge_dir.mkdir(exist_ok=True)
        self.graph_dir.mkdir(exist_ok=True)

    def process_all_subjects(self, max_files_per_subject: int = None) -> Dict[str, Any]:
        """处理所有学科的数据"""
        logger.info("开始处理多学科数据")

        all_parsed_documents = []
        all_knowledge_data = []
        processing_stats = {}

        for subject_name, config in self.data_paths.items():
            logger.info(f"\n开始处理学科: {subject_name}")
            logger.info(f"数据源: {config['source_dir']}")

            # 检查数据源是否存在
            if not config['source_dir'].exists():
                logger.warning(f"数据源目录不存在: {config['source_dir']}")
                continue

            # 解析PPT文件
            parsed_docs = self._parse_subject_ppts(
                subject_name,
                config['source_dir'],
                config['pattern'],
                max_files_per_subject
            )

            if parsed_docs:
                all_parsed_documents.extend(parsed_docs)

                # 知识抽取
                knowledge_data = self._extract_knowledge_from_documents(parsed_docs)
                all_knowledge_data.extend(knowledge_data)

                # 统计信息
                processing_stats[subject_name] = {
                    'parsed_files': len(parsed_docs),
                    'total_slides': sum(doc.total_slides for doc in parsed_docs),
                    'knowledge_extracted': len(knowledge_data)
                }

                logger.info(f"{subject_name} 处理完成: {len(parsed_docs)} 文件, "
                           f"{processing_stats[subject_name]['total_slides']} 页")
            else:
                logger.warning(f"{subject_name} 没有成功解析的文件")

        # 构建统一知识图谱
        logger.info(f"\n开始构建统一知识图谱")
        graph = self.graph_builder.build_graph_from_knowledge(all_knowledge_data)

        # 获取图统计信息
        graph_stats = self.graph_builder.get_graph_statistics()
        analysis = self.graph_builder.analyze_knowledge_structure()

        # 保存数据
        self._save_all_data(
            all_parsed_documents,
            all_knowledge_data,
            graph,
            processing_stats
        )

        # 生成最终报告
        final_report = {
            'processing_time': time.strftime("%Y-%m-%d %H:%M:%S"),
            'subjects_processed': list(processing_stats.keys()),
            'subject_statistics': processing_stats,
            'overall_statistics': {
                'total_files': len(all_parsed_documents),
                'total_slides': sum(doc.total_slides for doc in all_parsed_documents),
                'total_knowledge_documents': len(all_knowledge_data)
            },
            'graph_statistics': {
                'nodes': graph_stats.total_nodes,
                'edges': graph_stats.total_edges,
                'connected_components': graph_stats.connected_components,
                'density': graph_stats.density,
                'average_degree': graph_stats.average_degree,
                'edge_types': graph_stats.edge_types
            },
            'knowledge_analysis': analysis
        }

        # 保存最终报告
        report_path = self.output_dir / "final_report.json"
        with open(report_path, 'w', encoding='utf-8') as f:
            json.dump(final_report, f, ensure_ascii=False, indent=2)

        logger.info(f"\n数据处理完成!")
        logger.info(f"最终报告已保存到: {report_path}")
        logger.info(f"知识图谱数据已保存到: {self.graph_dir}")

        return final_report

    def _parse_subject_ppts(self, subject_name: str, source_dir: Path,
                           pattern: str, max_files: int = None) -> List[Any]:
        """解析指定学科的PPT文件"""
        logger.info(f"开始解析 {subject_name} PPT文件")

        # 查找PPT文件
        ppt_files = list(source_dir.glob(pattern))
        ppt_files = [f for f in ppt_files if not f.name.startswith("~$")]

        if max_files:
            ppt_files = ppt_files[:max_files]

        logger.info(f"找到 {len(ppt_files)} 个PPT文件")

        parsed_documents = []
        successful_files = 0

        for ppt_file in ppt_files:
            try:
                logger.info(f"正在解析: {ppt_file.name}")

                # 使用统一解析器
                document = self.parser.parse_ppt(str(ppt_file))

                if document.total_slides > 0:
                    parsed_documents.append(document)
                    successful_files += 1

                    # 保存解析结果
                    output_filename = f"{subject_name}_{document.file_name.replace('.pptx', '_parsed.json')}"
                    output_path = self.processed_dir / output_filename
                    self.parser.save_parsed_data(document, str(output_path))

                    logger.info(f"  成功: {document.total_slides} 页, 学科: {document.subject_area}")
                else:
                    logger.warning(f"  跳过: 无内容")

            except Exception as e:
                logger.error(f"  失败: {str(e)}")
                continue

        logger.info(f"{subject_name} PPT解析完成: {successful_files}/{len(ppt_files)} 成功")
        return parsed_documents

    def _extract_knowledge_from_documents(self, documents: List[Any]) -> List[Dict[str, Any]]:
        """从文档中抽取知识"""
        logger.info("开始知识抽取")

        knowledge_data_list = []

        for document in documents:
            try:
                # 转换文档为字典格式
                document_dict = {
                    'file_name': document.file_name,
                    'subject_area': document.subject_area,
                    'total_slides': document.total_slides,
                    'slides': [
                        {
                            'slide_number': slide.slide_number,
                            'title': slide.title,
                            'content': slide.content,
                            'notes': slide.notes,
                            'slide_layout': slide.slide_layout
                        }
                        for slide in document.slides
                    ]
                }

                # 知识抽取
                knowledge_data = self.knowledge_extractor.extract_knowledge_from_document(document_dict)
                knowledge_data_list.append(knowledge_data)

                # 保存知识数据
                output_filename = f"{document.subject_area}_{document.file_name.replace('.pptx', '_knowledge.json')}"
                output_path = self.knowledge_dir / output_filename
                self.knowledge_extractor.save_knowledge_data(knowledge_data, str(output_path))

                logger.info(f"  知识抽取完成: {knowledge_data['statistics']['total_entities']} 实体, "
                           f"{knowledge_data['statistics']['total_relations']} 关系")

            except Exception as e:
                logger.error(f"知识抽取失败 {document.file_name}: {str(e)}")
                continue

        logger.info(f"知识抽取完成: 处理了 {len(knowledge_data_list)} 个文档")
        return knowledge_data_list

    def _save_all_data(self, parsed_documents: List[Any],
                      knowledge_data_list: List[Dict[str, Any]],
                      graph, processing_stats: Dict[str, Any]):
        """保存所有数据"""
        logger.info("保存数据到文件")

        # 1. 保存图数据
        graph_path = self.graph_dir / "unified_knowledge_graph.json"
        self.graph_builder.save_graph_data(str(graph_path))

        # 2. 保存图数据为NetworkX格式（兼容现有代码）
        nx_graph_path = self.graph_dir / "networkx_graph.json"
        import networkx as nx
        nx_data = nx.node_link_data(graph)
        with open(nx_graph_path, 'w', encoding='utf-8') as f:
            json.dump(nx_data, f, ensure_ascii=False, indent=2)

        # 3. 保存统计信息
        stats_path = self.graph_dir / "processing_statistics.json"
        with open(stats_path, 'w', encoding='utf-8') as f:
            json.dump(processing_stats, f, ensure_ascii=False, indent=2)

        # 4. 导出CSV格式
        csv_dir = self.output_dir / "csv_export"
        self.graph_builder.export_to_csv(str(csv_dir))

        logger.info("所有数据保存完成")

    def process_single_subject(self, subject_name: str, max_files: int = None) -> Dict[str, Any]:
        """处理单个学科的数据"""
        if subject_name not in self.data_paths:
            raise ValueError(f"不支持的学科: {subject_name}")

        config = self.data_paths[subject_name]

        if not config['source_dir'].exists():
            raise FileNotFoundError(f"数据源目录不存在: {config['source_dir']}")

        logger.info(f"处理单个学科: {subject_name}")

        # 解析PPT
        parsed_docs = self._parse_subject_ppts(
            subject_name,
            config['source_dir'],
            config['pattern'],
            max_files
        )

        if not parsed_docs:
            return {'error': '没有成功解析的文件'}

        # 知识抽取
        knowledge_data = self._extract_knowledge_from_documents(parsed_docs)

        # 构建图
        graph = self.graph_builder.build_graph_from_knowledge(knowledge_data)
        stats = self.graph_builder.get_graph_statistics()

        # 保存数据
        self._save_all_data(parsed_docs, knowledge_data, graph, {subject_name: {
            'parsed_files': len(parsed_docs),
            'total_slides': sum(doc.total_slides for doc in parsed_docs),
            'knowledge_extracted': len(knowledge_data)
        }})

        return {
            'subject': subject_name,
            'parsed_files': len(parsed_docs),
            'total_slides': sum(doc.total_slides for doc in parsed_docs),
            'graph_nodes': stats.total_nodes,
            'graph_edges': stats.total_edges,
            'status': 'success'
        }

    def update_existing_system(self):
        """更新现有系统，集成新数据"""
        logger.info("更新现有系统")

        # 检查现有数据
        existing_graph_path = self.graph_dir / "networkx_graph.json"

        if existing_graph_path.exists():
            logger.info("检测到现有图数据，进行增量更新")
            # TODO: 实现增量更新逻辑
            pass

        # 重新处理所有数据
        return self.process_all_subjects()


def main():
    """主函数"""
    processor = UnifiedDataProcessor()

    print("多学科金融知识图谱数据处理器")
    print("=" * 50)

    while True:
        print("\n选择处理模式:")
        print("1. 处理所有学科数据")
        print("2. 仅处理货币金融学")
        print("3. 仅处理公司金融")
        print("4. 更新现有系统")
        print("0. 退出")

        choice = input("\n请选择 (0-4): ").strip()

        try:
            if choice == "1":
                result = processor.process_all_subjects()
                print(f"\n处理完成!")
                print(f"总计文件: {result['overall_statistics']['total_files']}")
                print(f"总计幻灯片: {result['overall_statistics']['total_slides']}")
                print(f"图谱节点: {result['graph_statistics']['nodes']}")
                print(f"图谱边: {result['graph_statistics']['edges']}")

            elif choice == "2":
                result = processor.process_single_subject("货币金融学")
                print(f"\n货币金融学处理完成!")
                print(f"文件数: {result['parsed_files']}")
                print(f"幻灯片数: {result['total_slides']}")
                print(f"图谱节点: {result['graph_nodes']}")
                print(f"图谱边: {result['graph_edges']}")

            elif choice == "3":
                result = processor.process_single_subject("公司金融")
                print(f"\n公司金融处理完成!")
                print(f"文件数: {result['parsed_files']}")
                print(f"幻灯片数: {result['total_slides']}")
                print(f"图谱节点: {result['graph_nodes']}")
                print(f"图谱边: {result['graph_edges']}")

            elif choice == "4":
                result = processor.update_existing_system()
                print(f"\n系统更新完成!")

            elif choice == "0":
                print("退出程序")
                break

            else:
                print("无效选择，请重试")

        except Exception as e:
            print(f"处理失败: {str(e)}")
            logger.error(f"处理失败: {str(e)}")


if __name__ == "__main__":
    main()