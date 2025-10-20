# -*- coding: utf-8 -*-
"""
货币金融学知识抽取模块
从解析的PPT内容中提取实体、关系和概念层次
"""

import re
import json
import jieba
import jieba.posseg as pseg
from typing import List, Dict, Any, Set, Tuple
from dataclasses import dataclass
from collections import defaultdict, Counter


@dataclass
class Entity:
    """实体数据类"""
    name: str
    category: str
    aliases: List[str]
    description: str
    source: str
    confidence: float


@dataclass
class Relation:
    """关系数据类"""
    subject: str
    predicate: str
    object: str
    confidence: float
    source: str
    context: str


@dataclass
class ConceptHierarchy:
    """概念层次数据类"""
    parent: str
    child: str
    relation_type: str
    confidence: float


class MonetaryFinanceKnowledgeExtractor:
    """货币金融学知识抽取器"""

    def __init__(self):
        self._init_dictionaries()
        self._load_financial_ontology()
        self.positive_patterns = self._load_positive_patterns()
        self.relation_patterns = self._load_relation_patterns()

    def _init_dictionaries(self):
        """初始化专业词典"""
        # 货币金融学专业术语
        financial_terms = [
            # 货币基础概念
            "货币", "货币制度", "货币供给", "货币需求", "货币职能", "货币形式", "货币层次",
            "价值尺度", "流通手段", "支付手段", "贮藏手段", "世界货币", "流动性",

            # 利率相关
            "利率", "利息", "收益率", "贴现率", "名义利率", "实际利率", "基准利率",
            "利率决定", "利率计算", "利率结构", "利率期限结构",

            # 金融市场
            "金融市场", "金融机构", "金融工具", "金融监管", "金融体系", "金融创新",
            "商业银行", "中央银行", "投资银行", "保险公司", "证券公司", "基金公司",

            # 货币制度
            "银本位", "金本位", "金银复本位", "信用本位", "布雷顿森林体系",
            "本位货币", "辅币", "法偿", "无限法偿", "有限法偿",

            # 货币层次
            "M0", "M1", "M2", "M3", "M4", "狭义货币", "广义货币", "流通中现金",
            "活期存款", "定期存款", "储蓄存款", "准货币",

            # 金融工具
            "股票", "债券", "票据", "存款", "贷款", "衍生品", "期货", "期权",
            "可转让支付命令账户", "自动转账服务账户", "货币市场存款账户", "大额可转让定期存单",

            # 中央银行与货币政策
            "中央银行", "央行", "货币政策", "货币工具", "存款准备金", "再贴现", "公开市场操作",
            "基础货币", "货币乘数", "通货膨胀", "通货紧缩",

            # 数字货币
            "数字货币", "加密货币", "比特币", "区块链", "人民银行数字货币", "电子货币"
        ]

        # 添加到jieba词典
        for term in financial_terms:
            jieba.add_word(term, freq=1000)

    def _load_financial_ontology(self):
        """加载货币金融学本体结构"""
        self.ontology = {
            "货币": {
                "children": ["货币职能", "货币形式", "货币制度", "货币层次"],
                "attributes": ["流动性", "法偿性", "价值尺度"]
            },
            "货币职能": {
                "children": ["价值尺度", "流通手段", "支付手段", "贮藏手段", "世界货币"],
                "attributes": ["普遍接受性", "价值代表性"]
            },
            "货币制度": {
                "children": ["银本位", "金本位", "金银复本位", "信用本位"],
                "attributes": ["金属含量", "自由铸造", "自由兑换"]
            },
            "金融市场": {
                "children": ["货币市场", "资本市场", "衍生品市场"],
                "attributes": ["交易工具", "参与主体", "监管机制"]
            },
            "金融机构": {
                "children": ["商业银行", "中央银行", "投资银行", "保险公司", "证券公司"],
                "attributes": ["功能定位", "监管要求", "业务范围"]
            },
            "利率": {
                "children": ["名义利率", "实际利率", "基准利率", "市场利率"],
                "attributes": ["计算方式", "影响因素", "期限结构"]
            }
        }

    def _load_positive_patterns(self) -> List[Dict[str, str]]:
        """加载积极模式（实体识别模式）"""
        return [
            {"pattern": r"(\w+)是(\w+)的一种", "type": "上下位关系"},
            {"pattern": r"(\w+)包括(\w+)", "type": "包含关系"},
            {"pattern": r"(\w+)的特点是(\w+)", "type": "属性关系"},
            {"pattern": r"(\w+)可分为(\w+)", "type": "分类关系"},
            {"pattern": r"(\w+)也称为(\w+)", "type": "同义关系"},
            {"pattern": r"(\w+)是指(\w+)", "type": "定义关系"},
        ]

    def _load_relation_patterns(self) -> List[Dict[str, str]]:
        """加载关系抽取模式"""
        return [
            {"pattern": r"(\w+)影响(\w+)", "relation": "影响"},
            {"pattern": r"(\w+)决定(\w+)", "relation": "决定"},
            {"pattern": r"(\w+)产生(\w+)", "relation": "产生"},
            {"pattern": r"(\w+)导致(\w+)", "relation": "导致"},
            {"pattern": r"(\w+)促进(\w+)", "relation": "促进"},
            {"pattern": r"(\w+)抑制(\w+)", "relation": "抑制"},
            {"pattern": r"(\w+)基于(\w+)", "relation": "基于"},
            {"pattern": r"(\w+)依赖(\w+)", "relation": "依赖"},
        ]

    def extract_entities(self, text: str, source: str = "") -> List[Entity]:
        """从文本中抽取实体"""
        entities = []

        # 使用jieba进行分词和词性标注
        words = pseg.cut(text)

        # 提取名词和术语
        noun_candidates = []
        for word, flag in words:
            if flag in ['n', 'nz', 'ns', 'nt'] and len(word) >= 2:
                noun_candidates.append(word)

        # 基于频率和重要性筛选实体
        word_freq = Counter(noun_candidates)

        for word, freq in word_freq.items():
            if freq >= 1 or self._is_financial_term(word):  # 专业术语或高频词
                category = self._classify_entity(word)
                description = self._extract_description(text, word)

                entity = Entity(
                    name=word,
                    category=category,
                    aliases=self._find_aliases(word, text),
                    description=description,
                    source=source,
                    confidence=self._calculate_entity_confidence(word, freq, text)
                )
                entities.append(entity)

        return entities

    def extract_relations(self, text: str, source: str = "") -> List[Relation]:
        """从文本中抽取关系"""
        relations = []

        # 使用模式匹配抽取关系
        for pattern_info in self.relation_patterns:
            pattern = pattern_info["pattern"]
            relation_type = pattern_info["relation"]

            matches = re.finditer(pattern, text)
            for match in matches:
                if len(match.groups()) >= 2:
                    subject = match.group(1).strip()
                    object = match.group(2).strip()

                    # 验证主体和客体是否为有效实体
                    if self._is_valid_entity(subject) and self._is_valid_entity(object):
                        relation = Relation(
                            subject=subject,
                            predicate=relation_type,
                            object=object,
                            confidence=0.8,
                            source=source,
                            context=match.group(0)
                        )
                        relations.append(relation)

        # 抽取分类关系（is-a关系）
        for pattern_info in self.positive_patterns:
            if pattern_info["type"] == "上下位关系":
                pattern = pattern_info["pattern"]
                matches = re.finditer(pattern, text)
                for match in matches:
                    if len(match.groups()) >= 2:
                        child = match.group(1).strip()
                        parent = match.group(2).strip()

                        if self._is_valid_entity(child) and self._is_valid_entity(parent):
                            relation = Relation(
                                subject=child,
                                predicate="is-a",
                                object=parent,
                                confidence=0.9,
                                source=source,
                                context=match.group(0)
                            )
                            relations.append(relation)

        return relations

    def extract_concept_hierarchy(self, text: str, source: str = "") -> List[ConceptHierarchy]:
        """抽取概念层次结构"""
        hierarchies = []

        # 基于本体结构抽取层次关系
        for parent, info in self.ontology.items():
            if parent in text:
                for child in info["children"]:
                    if child in text:
                        hierarchy = ConceptHierarchy(
                            parent=parent,
                            child=child,
                            relation_type="子类关系",
                            confidence=0.9
                        )
                        hierarchies.append(hierarchy)

        # 基于文本模式抽取层次关系
        hierarchy_patterns = [
            r"(\w+)包括(\w+)",
            r"(\w+)分为(\w+)",
            r"(\w+)有(\w+)等",
            r"(\w+)如(\w+)"
        ]

        for pattern in hierarchy_patterns:
            matches = re.finditer(pattern, text)
            for match in matches:
                if len(match.groups()) >= 2:
                    parent = match.group(1).strip()
                    child = match.group(2).strip()

                    if self._is_valid_entity(parent) and self._is_valid_entity(child):
                        hierarchy = ConceptHierarchy(
                            parent=parent,
                            child=child,
                            relation_type="包含关系",
                            confidence=0.7
                        )
                        hierarchies.append(hierarchy)

        return hierarchies

    def _is_financial_term(self, term: str) -> bool:
        """判断是否为金融术语"""
        # 检查是否在本体中定义
        for parent, info in self.ontology.items():
            if parent == term or term in info["children"] or term in info["attributes"]:
                return True
        return False

    def _classify_entity(self, entity: str) -> str:
        """对实体进行分类"""
        for category, terms in {
            "货币概念": ["货币", "货币制度", "货币职能", "货币形式", "货币层次"],
            "利率概念": ["利率", "利息", "收益率", "贴现率"],
            "金融机构": ["银行", "央行", "保险公司", "证券公司", "基金公司"],
            "金融工具": ["股票", "债券", "票据", "存款", "贷款"],
            "金融市场": ["货币市场", "资本市场", "衍生品市场"],
            "货币政策": ["货币政策", "货币工具", "存款准备金", "再贴现"]
        }.items():
            if any(term in entity for term in terms):
                return category

        return "其他概念"

    def _extract_description(self, text: str, entity: str) -> str:
        """提取实体描述"""
        # 查找包含实体的句子
        sentences = re.split(r'[。；！]', text)
        for sentence in sentences:
            if entity in sentence:
                # 提取定义性描述
                if any(keyword in sentence for keyword in ["是", "指", "定义为", "称为"]):
                    return sentence.strip()

        return ""

    def _find_aliases(self, entity: str, text: str) -> List[str]:
        """查找实体的别名"""
        aliases = []

        # 查找同义关系
        alias_patterns = [
            f"{entity}也称为(.+)",
            f"{entity}简称(.+)",
            f"{entity}俗称(.+)",
            f"(.+)也称为{entity}"
        ]

        for pattern in alias_patterns:
            matches = re.finditer(pattern, text)
            for match in matches:
                alias = match.group(1).strip()
                if alias and alias != entity:
                    aliases.append(alias)

        return list(set(aliases))

    def _calculate_entity_confidence(self, entity: str, freq: int, text: str) -> float:
        """计算实体置信度"""
        confidence = 0.5

        # 专业术语加分
        if self._is_financial_term(entity):
            confidence += 0.3

        # 频率加分
        confidence += min(freq * 0.1, 0.2)

        # 长度合理性加分
        if 2 <= len(entity) <= 8:
            confidence += 0.1

        return min(confidence, 1.0)

    def _is_valid_entity(self, entity: str) -> bool:
        """验证实体是否有效"""
        if len(entity) < 2 or len(entity) > 20:
            return False

        # 排除常见的无效词汇
        invalid_words = ["的", "了", "和", "与", "在", "是", "有", "等", "方面", "主要", "重要"]
        if entity in invalid_words:
            return False

        return True

    def process_parsed_documents(self, parsed_data_dir: str) -> Dict[str, Any]:
        """处理解析后的文档数据"""
        import json
        from pathlib import Path

        all_entities = []
        all_relations = []
        all_hierarchies = []
        processed_files = []

        # 处理所有解析后的JSON文件
        for json_file in Path(parsed_data_dir).glob("*_parsed.json"):
            try:
                with open(json_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)

                file_name = data['file_name']
                print(f"正在处理: {file_name}")

                # 合并所有文本内容
                all_text = ""
                for slide in data['slides']:
                    all_text += slide['title'] + " "
                    all_text += " ".join(slide['content']) + " "
                    if slide['notes']:
                        all_text += slide['notes'] + " "

                # 抽取知识
                entities = self.extract_entities(all_text, file_name)
                relations = self.extract_relations(all_text, file_name)
                hierarchies = self.extract_concept_hierarchy(all_text, file_name)

                all_entities.extend(entities)
                all_relations.extend(relations)
                all_hierarchies.extend(hierarchies)
                processed_files.append(file_name)

            except Exception as e:
                print(f"处理文件 {json_file} 时出错: {e}")

        # 去重和过滤
        unique_entities = self._deduplicate_entities(all_entities)
        unique_relations = self._deduplicate_relations(all_relations)
        unique_hierarchies = self._deduplicate_hierarchies(all_hierarchies)

        # 统计信息
        stats = {
            "processed_files": len(processed_files),
            "total_entities": len(unique_entities),
            "total_relations": len(unique_relations),
            "total_hierarchies": len(unique_hierarchies),
            "entity_categories": self._get_entity_category_stats(unique_entities)
        }

        return {
            "statistics": stats,
            "entities": [self._entity_to_dict(e) for e in unique_entities],
            "relations": [self._relation_to_dict(r) for r in unique_relations],
            "hierarchies": [self._hierarchy_to_dict(h) for h in unique_hierarchies],
            "processed_files": processed_files
        }

    def _deduplicate_entities(self, entities: List[Entity]) -> List[Entity]:
        """实体去重"""
        entity_dict = {}

        for entity in entities:
            key = entity.name.lower()
            if key not in entity_dict or entity.confidence > entity_dict[key].confidence:
                entity_dict[key] = entity

        return list(entity_dict.values())

    def _deduplicate_relations(self, relations: List[Relation]) -> List[Relation]:
        """关系去重"""
        relation_dict = {}

        for relation in relations:
            key = (relation.subject.lower(), relation.predicate, relation.object.lower())
            if key not in relation_dict or relation.confidence > relation_dict[key].confidence:
                relation_dict[key] = relation

        return list(relation_dict.values())

    def _deduplicate_hierarchies(self, hierarchies: List[ConceptHierarchy]) -> List[ConceptHierarchy]:
        """概念层次去重"""
        hierarchy_dict = {}

        for hierarchy in hierarchies:
            key = (hierarchy.parent.lower(), hierarchy.child.lower())
            if key not in hierarchy_dict or hierarchy.confidence > hierarchy_dict[key].confidence:
                hierarchy_dict[key] = hierarchy

        return list(hierarchy_dict.values())

    def _get_entity_category_stats(self, entities: List[Entity]) -> Dict[str, int]:
        """获取实体类别统计"""
        category_count = Counter()
        for entity in entities:
            category_count[entity.category] += 1
        return dict(category_count)

    def _entity_to_dict(self, entity: Entity) -> Dict[str, Any]:
        """实体转字典"""
        return {
            "name": entity.name,
            "category": entity.category,
            "aliases": entity.aliases,
            "description": entity.description,
            "source": entity.source,
            "confidence": entity.confidence
        }

    def _relation_to_dict(self, relation: Relation) -> Dict[str, Any]:
        """关系转字典"""
        return {
            "subject": relation.subject,
            "predicate": relation.predicate,
            "object": relation.object,
            "confidence": relation.confidence,
            "source": relation.source,
            "context": relation.context
        }

    def _hierarchy_to_dict(self, hierarchy: ConceptHierarchy) -> Dict[str, Any]:
        """概念层次转字典"""
        return {
            "parent": hierarchy.parent,
            "child": hierarchy.child,
            "relation_type": hierarchy.relation_type,
            "confidence": hierarchy.confidence
        }

    def save_knowledge_graph(self, knowledge_data: Dict[str, Any], output_path: str):
        """保存知识图谱数据"""
        # 确保输出目录存在
        import os
        os.makedirs(os.path.dirname(output_path), exist_ok=True)

        # 保存为JSON文件
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(knowledge_data, f, ensure_ascii=False, indent=2)

        print(f"知识图谱数据已保存到: {output_path}")


def main():
    """测试函数"""
    extractor = MonetaryFinanceKnowledgeExtractor()

    # 处理解析后的文档
    parsed_data_dir = "../data/processed"
    output_path = "../data/graph/monetary_finance_knowledge_graph.json"

    try:
        print("开始抽取货币金融学知识...")
        knowledge_data = extractor.process_parsed_documents(parsed_data_dir)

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
        extractor.save_knowledge_graph(knowledge_data, output_path)

        # 显示部分实体和关系
        print(f"\n主要实体示例:")
        for entity in knowledge_data["entities"][:10]:
            print(f"  - {entity['name']} ({entity['category']}) - 置信度: {entity['confidence']:.2f}")

        print(f"\n主要关系示例:")
        for relation in knowledge_data["relations"][:10]:
            print(f"  - {relation['subject']} -> {relation['predicate']} -> {relation['object']}")

    except Exception as e:
        print(f"知识抽取失败: {str(e)}")


if __name__ == "__main__":
    main()