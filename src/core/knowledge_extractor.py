# -*- coding: utf-8 -*-
"""
统一知识抽取器
支持多学科金融知识抽取和关系识别
"""

import re
import json
import jieba
import jieba.posseg as pseg
import logging
from typing import List, Dict, Any, Tuple, Set
from dataclasses import dataclass, asdict
from pathlib import Path

# 配置日志
logger = logging.getLogger(__name__)

@dataclass
class KnowledgeEntity:
    """知识实体"""
    name: str
    category: str
    description: str = ""
    source: str = ""
    confidence: float = 0.0
    slide_number: int = 0
    subject_area: str = ""

@dataclass
class KnowledgeRelation:
    """知识关系"""
    subject: str
    predicate: str
    object: str
    confidence: float = 0.0
    source: str = ""
    slide_number: int = 0
    subject_area: str = ""

@dataclass
class HierarchyRelation:
    """层次关系"""
    parent: str
    child: str
    relation_type: str  # "is_a", "part_of", "contains"
    confidence: float = 0.0
    source: str = ""
    subject_area: str = ""

class UnifiedKnowledgeExtractor:
    """统一知识抽取器"""

    def __init__(self):
        # 加载jieba分词
        jieba.initialize()

        # 多学科专业词典
        self._load_domain_dictionaries()

        # 关系模式
        self._load_relation_patterns()

        # 概念层次结构
        self._load_concept_hierarchy()

    def _load_domain_dictionaries(self):
        """加载多学科专业词典"""
        # 货币金融学词典
        monetary_terms = [
            "货币", "货币制度", "货币供给", "货币需求", "货币职能", "货币形式", "货币层次",
            "价值尺度", "流通手段", "支付手段", "贮藏手段", "世界货币", "流动性",
            "利率", "利息", "收益率", "贴现率", "名义利率", "实际利率", "基准利率",
            "金融市场", "金融机构", "金融工具", "金融监管", "金融体系", "金融创新",
            "中央银行", "央行", "货币政策", "货币工具", "存款准备金", "再贴现",
            "通货膨胀", "通胀", "物价水平", "购买力", "通货紧缩",
            "商业银行", "投资银行", "证券公司", "保险公司", "基金公司",
            "股票", "债券", "期货", "期权", "衍生品", "外汇"
        ]

        # 公司金融词典
        corporate_terms = [
            "公司", "企业", "股份公司", "有限责任公司", "上市公司", "股东", "股东大会",
            "董事会", "监事会", "管理层", "独立董事", "公司治理",
            "资本结构", "股权", "债权", "股东权益", "负债", "资产负债率", "杠杆",
            "融资", "股权融资", "债权融资", "IPO", "配股", "增发", "可转债",
            "投资", "项目投资", "资本预算", "NPV", "IRR", "回收期", "净现值",
            "估值", "DCF", "市盈率", "市净率", "现金流折现", "企业价值", "EBITDA",
            "营运资本", "现金流", "财务报表", "资产负债表", "利润表", "现金流量表",
            "资本成本", "WACC", "贝塔系数", "风险溢价", "无风险利率",
            "并购", "重组", "分拆", "剥离", "杠杆收购", "管理层收购"
        ]

        # 通用金融术语
        common_terms = [
            "风险", "收益", "流动性", "期限", "信用", "市场", "监管",
            "资产", "负债", "权益", "现金流", "利润", "成本", "价值",
            "投资", "融资", "交易", "价格", "利率", "汇率", "通胀"
        ]

        # 使用内置分类和层次结构
        self.financial_categories = {}
        self.financial_hierarchy = {}

        # 添加到jieba词典
        for term in monetary_terms + corporate_terms + common_terms:
            jieba.add_word(term, freq=1000)

        # 存储分类词典
        self.domain_terms = {
            "货币金融学": set(monetary_terms),
            "公司金融": set(corporate_terms),
            "通用": set(common_terms)
        }

    def _load_relation_patterns(self):
        """加载20+种金融关系抽取模式"""
        self.relation_patterns = {
            # 1. 定义类关系
            "定义关系": [
                r"(.+)是(.+)",
                r"(.+)指(.+)",
                r"(.+)即为(.+)",
                r"(.+)称为(.+)",
                r"(.+)定义为(.+)",
                r"所谓(.+)，是指(.+)"
            ],

            # 2. 层次结构关系
            "包含关系": [
                r"(.+)包含(.+)",
                r"(.+)包括(.+)",
                r"(.+)由(.+)组成",
                r"(.+)有(.+)构成",
                r"(.+)涵盖(.+)",
                r"(.+)范围内包括(.+)"
            ],

            # 3. 分类关系
            "分类关系": [
                r"(.+)分为(.+)",
                r"(.+)可分为(.+)",
                r"(.+)类型有(.+)",
                r"(.+)种类包括(.+)",
                r"(.+)类别包括(.+)",
                r"(.+)主要有(.+)"
            ],

            # 4. 因果影响关系
            "影响关系": [
                r"(.+)影响(.+)",
                r"(.+)决定(.+)",
                r"(.+)导致(.+)",
                r"(.+)促进(.+)",
                r"(.+)抑制(.+)",
                r"(.+)引发(.+)",
                r"(.+)造成(.+)"
            ],

            # 5. 功能目的关系
            "功能关系": [
                r"(.+)具有(.+)功能",
                r"(.+)用于(.+)",
                r"(.+)实现(.+)",
                r"(.+)支持(.+)",
                r"(.+)目的是(.+)",
                r"(.+)作用是(.+)"
            ],

            # 6. 比较关系
            "比较关系": [
                r"(.+)比(.+)(.+)",
                r"(.+)优于(.+)",
                r"(.+)低于(.+)",
                r"(.+)高于(.+)",
                r"(.+)与(.+)相似",
                r"(.+)和(.+)相同"
            ],

            # 7. 条件关系
            "条件关系": [
                r"如果(.+)，则(.+)",
                r"当(.+)时，(.+)",
                r"在(.+)条件下，(.+)",
                r"(.+)需要(.+)",
                r"(.+)依赖于(.+)"
            ],

            # 8. 时间关系
            "时间关系": [
                r"(.+)之前(.+)",
                r"(.+)之后(.+)",
                r"(.+)同时(.+)",
                r"(.+)期间(.+)",
                r"(.+)初期(.+)",
                r"(.+)后期(.+)"
            ],

            # 9. 数量关系
            "数量关系": [
                r"(.+)增加(.+)",
                r"(.+)减少(.+)",
                r"(.+)达到(.+)",
                r"(.+)超过(.+)",
                r"(.+)低于(.+)",
                r"(.+)比例为(.+)"
            ],

            # 10. 风险关系
            "风险关系": [
                r"(.+)风险包括(.+)",
                r"(.+)面临(.+)风险",
                r"(.+)存在(.+)风险",
                r"(.+)可能导致(.+)风险",
                r"(.+)防范(.+)风险"
            ],

            # 11. 收益关系
            "收益关系": [
                r"(.+)收益为(.+)",
                r"(.+)产生(.+)收益",
                r"(.+)获得(.+)收益",
                r"(.+)收益率(.+)",
                r"(.+)回报率(.+)"
            ],

            # 12. 成本关系
            "成本关系": [
                r"(.+)成本为(.+)",
                r"(.+)花费(.+)",
                r"(.+)需要(.+)成本",
                r"(.+)代价是(.+)",
                r"(.+)费用(.+)"
            ],

            # 13. 政策关系
            "政策关系": [
                r"(.+)政策规定(.+)",
                r"(.+)法规要求(.+)",
                r"(.+)制度规定(.+)",
                r"(.+)监管要求(.+)",
                r"(.+)合规要求(.+)"
            ],

            # 14. 市场关系
            "市场关系": [
                r"(.+)市场(.+)",
                r"(.+)交易(.+)",
                r"(.+)买卖(.+)",
                r"(.+)价格(.+)",
                r"(.+)行情(.+)"
            ],

            # 15. 评级关系
            "评级关系": [
                r"(.+)评级为(.+)",
                r"(.+)信用等级(.+)",
                r"(.+)被评为(.+)",
                r"(.+)级别(.+)",
                r"(.+)等级(.+)"
            ],

            # 16. 质量关系
            "质量关系": [
                r"(.+)质量(.+)",
                r"(.+)水平(.+)",
                r"(.+)标准(.+)",
                r"(.+)状况(.+)",
                r"(.+)表现(.+)"
            ],

            # 17. 流程关系
            "流程关系": [
                r"(.+)流程是(.+)",
                r"(.+)程序包括(.+)",
                r"(.+)步骤是(.+)",
                r"(.+)方法(.+)",
                r"(.+)途径(.+)"
            ],

            # 18. 主体关系
            "主体关系": [
                r"(.+)主体是(.+)",
                r"(.+)由(.+)负责",
                r"(.+)管理(.+)",
                r"(.+)控制(.+)",
                r"(.+)运营(.+)"
            ],

            # 19. 产权关系
            "产权关系": [
                r"(.+)所有权属于(.+)",
                r"(.+)股权结构(.+)",
                r"(.+)控股(.+)",
                r"(.+)持股(.+)",
                r"(.+)股东(.+)"
            ],

            # 20. 转换关系
            "转换关系": [
                r"(.+)转换为(.+)",
                r"(.+)变为(.+)",
                r"(.+)演变为(.+)",
                r"(.+)发展成(.+)",
                r"(.+)转型为(.+)"
            ],

            # 21. 地理关系
            "地理关系": [
                r"(.+)地区(.+)",
                r"(.+)国家(.+)",
                r"(.+)市场(.+)",
                r"(.+)区域(.+)",
                r"(.+)全球(.+)"
            ],

            # 22. 技术关系
            "技术关系": [
                r"(.+)技术(.+)",
                r"(.+)系统(.+)",
                r"(.+)平台(.+)",
                r"(.+)工具(.+)",
                r"(.+)方法(.+)"
            ]
        }

    def _load_concept_hierarchy(self):
        """加载概念层次结构"""
        self.concept_hierarchy = {
            "货币金融学": {
                "货币": {
                    "子概念": ["货币制度", "货币职能", "货币形式", "货币层次"],
                    "关系": "is_a"
                },
                "金融机构": {
                    "子概念": ["中央银行", "商业银行", "投资银行", "保险公司"],
                    "关系": "part_of"
                },
                "金融市场": {
                    "子概念": ["货币市场", "资本市场", "外汇市场", "衍生品市场"],
                    "关系": "part_of"
                }
            },
            "公司金融": {
                "公司": {
                    "子概念": ["股份公司", "有限责任公司", "上市公司"],
                    "关系": "is_a"
                },
                "融资": {
                    "子概念": ["股权融资", "债权融资", "内部融资"],
                    "关系": "part_of"
                },
                "投资": {
                    "子概念": ["项目投资", "证券投资", "并购投资"],
                    "关系": "part_of"
                }
            }
        }

    def extract_knowledge_from_document(self, document_data: Dict[str, Any]) -> Dict[str, Any]:
        """从文档数据中抽取知识"""
        subject_area = document_data.get('subject_area', '通用')
        file_name = document_data.get('file_name', '')
        slides = document_data.get('slides', [])

        entities = []
        relations = []
        hierarchies = []

        logger.info(f"开始抽取知识：{file_name} ({subject_area})")

        for slide in slides:
            slide_number = slide.get('slide_number', 0)
            title = slide.get('title', '')
            content = slide.get('content', [])
            notes = slide.get('notes', '')

            # 合并所有文本
            all_text = ' '.join([title] + content + [notes])

            # 抽取实体
            slide_entities = self._extract_entities(
                all_text, slide_number, file_name, subject_area
            )
            entities.extend(slide_entities)

            # 抽取关系
            slide_relations = self._extract_relations(
                all_text, slide_number, file_name, subject_area
            )
            relations.extend(slide_relations)

            # 抽取层次关系
            slide_hierarchies = self._extract_hierarchies(
                all_text, slide_number, file_name, subject_area
            )
            hierarchies.extend(slide_hierarchies)

        # 去重和优化
        entities = self._deduplicate_entities(entities)
        relations = self._deduplicate_relations(relations)
        hierarchies = self._deduplicate_hierarchies(hierarchies)

        result = {
            'document_info': {
                'file_name': file_name,
                'subject_area': subject_area,
                'total_slides': len(slides)
            },
            'entities': [asdict(entity) for entity in entities],
            'relations': [asdict(relation) for relation in relations],
            'hierarchies': [asdict(hierarchy) for hierarchy in hierarchies],
            'statistics': {
                'total_entities': len(entities),
                'total_relations': len(relations),
                'total_hierarchies': len(hierarchies),
                'entity_categories': self._count_entity_categories(entities),
                'relation_types': self._count_relation_types(relations)
            }
        }

        logger.info(f"知识抽取完成：实体 {len(entities)}，关系 {len(relations)}，层次 {len(hierarchies)}")
        return result

    def _extract_entities(self, text: str, slide_number: int, source: str, subject_area: str) -> List[KnowledgeEntity]:
        """从文本中抽取实体"""
        entities = []

        # 分词和词性标注
        words = pseg.cut(text)

        # 存储候选实体
        candidate_entities = []

        for word, flag in words:
            # 检查是否是专业术语
            if self._is_domain_term(word, subject_area):
                candidate_entities.append({
                    'name': word,
                    'pos': flag,
                    'confidence': self._calculate_entity_confidence(word, flag, subject_area)
                })

        # 过滤和优化实体
        for candidate in candidate_entities:
            if candidate['confidence'] > 0.5:  # 置信度阈值
                entity = KnowledgeEntity(
                    name=candidate['name'],
                    category=self._classify_entity(candidate['name'], subject_area),
                    description=self._extract_entity_description(candidate['name'], text),
                    source=source,
                    confidence=candidate['confidence'],
                    slide_number=slide_number,
                    subject_area=subject_area
                )
                entities.append(entity)

        return entities

    def _extract_relations(self, text: str, slide_number: int, source: str, subject_area: str) -> List[KnowledgeRelation]:
        """从文本中抽取关系"""
        relations = []

        for relation_type, patterns in self.relation_patterns.items():
            for pattern in patterns:
                matches = re.finditer(pattern, text)
                for match in matches:
                    subject = match.group(1).strip()
                    predicate = self._extract_predicate(match.group(0), relation_type)
                    object = match.group(2).strip()

                    # 验证实体有效性
                    if (self._is_valid_entity(subject, subject_area) and
                        self._is_valid_entity(object, subject_area)):

                        relation = KnowledgeRelation(
                            subject=subject,
                            predicate=predicate,
                            object=object,
                            confidence=self._calculate_relation_confidence(match.group(0), relation_type),
                            source=source,
                            slide_number=slide_number,
                            subject_area=subject_area
                        )
                        relations.append(relation)

        return relations

    def _extract_hierarchies(self, text: str, slide_number: int, source: str, subject_area: str) -> List[HierarchyRelation]:
        """从文本中抽取层次关系"""
        hierarchies = []

        # 检查预定义的概念层次
        if subject_area in self.concept_hierarchy:
            hierarchy_data = self.concept_hierarchy[subject_area]

            for parent, info in hierarchy_data.items():
                if parent in text:
                    for child in info['子概念']:
                        if child in text:
                            hierarchy = HierarchyRelation(
                                parent=parent,
                                child=child,
                                relation_type=info['relation'],
                                confidence=0.8,
                                source=source,
                                slide_number=slide_number,
                                subject_area=subject_area
                            )
                            hierarchies.append(hierarchy)

        # 基于模式的层次关系抽取
        hierarchy_patterns = [
            (r"(.+)是(.+)的一种", "is_a"),
            (r"(.+)是(.+)的一部分", "part_of"),
            (r"(.+)包含(.+)", "contains"),
            (r"(.+)分为(.+)", "part_of")
        ]

        for pattern, relation_type in hierarchy_patterns:
            matches = re.finditer(pattern, text)
            for match in matches:
                parent = match.group(1).strip()
                child = match.group(2).strip()

                if (self._is_valid_entity(parent, subject_area) and
                    self._is_valid_entity(child, subject_area)):

                    hierarchy = HierarchyRelation(
                        parent=parent,
                        child=child,
                        relation_type=relation_type,
                        confidence=0.7,
                        source=source,
                        slide_number=slide_number,
                        subject_area=subject_area
                    )
                    hierarchies.append(hierarchy)

        return hierarchies

    def _is_domain_term(self, term: str, subject_area: str) -> bool:
        """检查是否是专业术语"""
        # 检查学科特定术语
        if subject_area in self.domain_terms:
            if term in self.domain_terms[subject_area]:
                return True

        # 检查通用术语
        if term in self.domain_terms['通用']:
            return True

        # 检查长度和词性
        if len(term) >= 2 and len(term) <= 8:
            return True

        return False

    def _calculate_entity_confidence(self, word: str, pos: str, subject_area: str) -> float:
        """计算实体置信度"""
        confidence = 0.5

        # 专业术语加分
        if subject_area in self.domain_terms and word in self.domain_terms[subject_area]:
            confidence += 0.3

        if word in self.domain_terms['通用']:
            confidence += 0.2

        # 词性加分
        if pos in ['n', 'nr', 'ns', 'nt', 'nz']:  # 名词类词性
            confidence += 0.2

        return min(confidence, 1.0)

    def _classify_entity(self, entity: str, subject_area: str) -> str:
        """分类实体"""
        # 基于学科分类
        if subject_area == "货币金融学":
            if any(keyword in entity for keyword in ["货币", "利率", "通胀"]):
                return "货币概念"
            elif any(keyword in entity for keyword in ["银行", "机构", "公司"]):
                return "金融机构"
            elif any(keyword in entity for keyword in ["股票", "债券", "期货", "期权"]):
                return "金融工具"

        elif subject_area == "公司金融":
            if any(keyword in entity for keyword in ["公司", "企业", "股东"]):
                return "公司概念"
            elif any(keyword in entity for keyword in ["融资", "投资", "并购"]):
                return "投融资概念"
            elif any(keyword in entity for keyword in ["估值", "财务", "报表"]):
                return "财务概念"

        return "其他概念"

    def _extract_entity_description(self, entity: str, text: str) -> str:
        """提取实体描述"""
        # 在文本中寻找实体附近的描述性内容
        sentences = re.split(r'[。！？；]', text)

        for sentence in sentences:
            if entity in sentence:
                # 提取包含实体的句子作为描述
                description = sentence.strip()
                if len(description) > 10 and len(description) < 200:
                    return description[:100] + "..." if len(description) > 100 else description

        return ""

    def _extract_predicate(self, match_text: str, relation_type: str) -> str:
        """提取关系谓词"""
        predicate_map = {
            "定义关系": "定义",
            "包含关系": "包含",
            "分类关系": "分类",
            "影响关系": "影响",
            "功能关系": "具有功能",
            "比较关系": "比较",
            "条件关系": "条件依赖",
            "时间关系": "时间关系",
            "数量关系": "数量关系",
            "风险关系": "风险关系",
            "收益关系": "收益关系",
            "成本关系": "成本关系",
            "政策关系": "政策规定",
            "市场关系": "市场关系",
            "评级关系": "评级关系",
            "质量关系": "质量关系",
            "流程关系": "流程关系",
            "主体关系": "主体关系",
            "产权关系": "产权关系",
            "转换关系": "转换关系",
            "地理关系": "地理关系",
            "技术关系": "技术关系"
        }

        return predicate_map.get(relation_type, "相关")

    def _calculate_relation_confidence(self, match_text: str, relation_type: str) -> float:
        """计算关系置信度"""
        # 基于关系类型的置信度
        type_confidence = {
            # 高置信度关系类型
            "定义关系": 0.85,
            "包含关系": 0.8,
            "分类关系": 0.8,
            "政策关系": 0.85,
            "评级关系": 0.8,

            # 中高置信度关系类型
            "影响关系": 0.7,
            "功能关系": 0.7,
            "数量关系": 0.75,
            "收益关系": 0.7,
            "成本关系": 0.7,
            "产权关系": 0.75,

            # 中等置信度关系类型
            "比较关系": 0.65,
            "条件关系": 0.6,
            "风险关系": 0.6,
            "市场关系": 0.6,
            "流程关系": 0.65,
            "主体关系": 0.65,
            "转换关系": 0.6,

            # 较低置信度关系类型
            "时间关系": 0.55,
            "质量关系": 0.5,
            "地理关系": 0.5,
            "技术关系": 0.5
        }

        confidence = type_confidence.get(relation_type, 0.5)

        # 基于文本特征调整置信度
        text_length = len(match_text)

        # 长度调整
        if 15 <= text_length <= 80:
            confidence += 0.1
        elif 80 < text_length <= 150:
            confidence += 0.05
        elif text_length > 150:
            confidence -= 0.1

        # 关键词调整
        high_confidence_keywords = ["是指", "定义为", "规定", "包括", "分为"]
        medium_confidence_keywords = ["影响", "促进", "支持", "需要", "依赖"]

        for keyword in high_confidence_keywords:
            if keyword in match_text:
                confidence += 0.05
                break

        for keyword in medium_confidence_keywords:
            if keyword in match_text:
                confidence += 0.03
                break

        # 结构复杂性调整
        if "，" in match_text or "。" in match_text:
            confidence += 0.02  # 完整句子更可信

        return min(confidence, 1.0)

    def _is_valid_entity(self, entity: str, subject_area: str) -> bool:
        """验证实体有效性"""
        # 长度检查
        if len(entity) < 2 or len(entity) > 20:
            return False

        # 专业术语检查
        if self._is_domain_term(entity, subject_area):
            return True

        # 通用词汇检查
        if entity in self.domain_terms['通用']:
            return True

        return False

    def _deduplicate_entities(self, entities: List[KnowledgeEntity]) -> List[KnowledgeEntity]:
        """去重实体"""
        seen = set()
        unique_entities = []

        for entity in entities:
            key = (entity.name, entity.category)
            if key not in seen:
                seen.add(key)
                unique_entities.append(entity)

        return unique_entities

    def _deduplicate_relations(self, relations: List[KnowledgeRelation]) -> List[KnowledgeRelation]:
        """去重关系"""
        seen = set()
        unique_relations = []

        for relation in relations:
            key = (relation.subject, relation.predicate, relation.object)
            if key not in seen:
                seen.add(key)
                unique_relations.append(relation)

        return unique_relations

    def _deduplicate_hierarchies(self, hierarchies: List[HierarchyRelation]) -> List[HierarchyRelation]:
        """去重层次关系"""
        seen = set()
        unique_hierarchies = []

        for hierarchy in hierarchies:
            key = (hierarchy.parent, hierarchy.child)
            if key not in seen:
                seen.add(key)
                unique_hierarchies.append(hierarchy)

        return unique_hierarchies

    def _count_entity_categories(self, entities: List[KnowledgeEntity]) -> Dict[str, int]:
        """统计实体类别"""
        categories = {}
        for entity in entities:
            categories[entity.category] = categories.get(entity.category, 0) + 1
        return categories

    def _count_relation_types(self, relations: List[KnowledgeRelation]) -> Dict[str, int]:
        """统计关系类型"""
        types = {}
        for relation in relations:
            types[relation.predicate] = types.get(relation.predicate, 0) + 1
        return types

    def save_knowledge_data(self, knowledge_data: Dict[str, Any], output_path: str):
        """保存知识数据"""
        output_dir = Path(output_path).parent
        output_dir.mkdir(parents=True, exist_ok=True)

        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(knowledge_data, f, ensure_ascii=False, indent=2)

        logger.info(f"知识数据已保存到: {output_path}")

    def batch_extract_knowledge(self, document_files: List[str]) -> List[Dict[str, Any]]:
        """批量抽取知识"""
        all_knowledge = []

        for file_path in document_files:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    document_data = json.load(f)

                knowledge_data = self.extract_knowledge_from_document(document_data)
                all_knowledge.append(knowledge_data)

                logger.info(f"完成处理: {Path(file_path).name}")

            except Exception as e:
                logger.error(f"处理文件失败 {file_path}: {str(e)}")

        return all_knowledge


def main():
    """测试函数"""
    extractor = UnifiedKnowledgeExtractor()

    # 测试知识抽取
    test_text = """
    货币是价值尺度和流通手段的统一。货币制度是指国家法律规定的货币流通的组织形式。
    金融机构包括中央银行、商业银行、投资银行等。中央银行是国家的银行，负责制定货币政策。
    """

    entities = extractor._extract_entities(test_text, 1, "test.pptx", "货币金融学")
    relations = extractor._extract_relations(test_text, 1, "test.pptx", "货币金融学")

    print(f"抽取到 {len(entities)} 个实体:")
    for entity in entities[:5]:
        print(f"  - {entity.name} ({entity.category})")

    print(f"\n抽取到 {len(relations)} 个关系:")
    for relation in relations[:5]:
        print(f"  - {relation.subject} -> {relation.predicate} -> {relation.object}")


if __name__ == "__main__":
    main()