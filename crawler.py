#!/usr/bin/env python3
"""
Deal on Deal 多平台聚合爬虫
仅使用 Python 标准库，零依赖

用法:
    python3 crawler.py                    # 爬取所有已实现平台
    python3 crawler.py --platform moneyhero
    python3 crawler.py --output ./data/db.json
    python3 crawler.py --verbose
    python3 crawler.py --seed             # 重新写入静态种子数据
"""

from __future__ import annotations

import argparse
import json
import logging
import re
import sys
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

# 配置
DEFAULT_DATA_DIR = Path(__file__).parent / "data"
DEFAULT_DATA_FILE = DEFAULT_DATA_DIR / "db.json"
LOG_FORMAT = "%(asctime)s - %(levelname)s - %(message)s"

# 平台配置
PLATFORMS = {
    "thebestdeal": {
        "name": "TheBestDeal",
        "url": "https://thebestdeal.asia/#/products?product_type=credit_card",
        "color": "#FF1493",
        "icon": "star",
    },
    "moneyhero": {
        "name": "MoneyHero",
        "url": "https://www.moneyhero.com.hk/zh/credit-card/best-deals",
        "color": "#0052ff",
        "icon": "zap",
    },
    "moneysmart": {
        "name": "MoneySmart",
        "url": "https://www.moneysmart.hk/zh-hk/credit-cards",
        "color": "#00cc88",
        "icon": "shield-check",
    },
    "hongkongcard": {
        "name": "HongKongCard",
        "url": "https://www.hongkongcard.com/cards",
        "color": "#003399",
        "icon": "credit-card",
    },
    "mrmiles": {
        "name": "MrMiles",
        "url": "https://www.mrmiles.hk/",
        "color": "#004a99",
        "icon": "plane",
    },
    "flyformiles": {
        "name": "FlyForMiles",
        "url": "https://flyformiles.hk/#",
        "color": "#00adef",
        "icon": "map",
    },
}

# 静态种子数据（作为 fallback 和初始数据）
STATIC_PRODUCTS = [
    {
        "id": "citi-cashback",
        "category": "credit-cards",
        "name_en": "Citi Cash Back Card",
        "name_zh": "花旗 Cash Back 信用卡",
        "specs": {"annualFee": "1st Year Free", "baseReward": "2% Dining", "type": "Cashback", "minIncome": "HK$120k"},
        "offers": {
            "thebestdeal": {"bank_reward": 800, "extra_options": [{"value": 600, "label": "HK$600 Apple"}, {"value": 700, "label": "HK$700 Cash Rebate"}], "process_time": "4-6 Weeks", "requirement": "HK$8,000 Spend", "offer_url": "https://thebestdeal.asia/#/products?product_type=credit_card"},
            "moneyhero": {"bank_reward": 800, "extra_options": [{"value": 300, "label": "HK$300 Coupon"}], "process_time": "16 Weeks", "requirement": "HK$8,000 Spend", "offer_url": "https://www.moneyhero.com.hk/zh/credit-card/all"},
            "moneysmart": {"bank_reward": 800, "extra_options": [], "process_time": "10-14 Weeks", "requirement": "HK$8,000 Spend", "offer_url": "https://www.moneysmart.hk/zh-hk/credit-cards"},
            "hongkongcard": {"bank_reward": 800, "extra_options": [{"value": 400, "label": "Supermarket Voucher"}], "process_time": "8 Weeks", "requirement": "HK$8,000 Spend", "offer_url": "https://www.hongkongcard.com/cards"},
            "mrmiles": {"bank_reward": 800, "extra_options": [{"value": 500, "label": "Cash Rebate"}], "process_time": "12 Weeks", "requirement": "HK$8,000 Spend", "offer_url": "https://www.mrmiles.hk/"},
            "flyformiles": {"bank_reward": 800, "extra_options": [{"value": 200, "label": "Cash Rebate"}], "process_time": "12 Weeks", "requirement": "HK$8,000 Spend", "offer_url": "https://flyformiles.hk/#"},
        },
        "reviews": [
            {"user": "Ka_Ho_92", "rating": 5, "comment_en": "TheBestDeal process was so fast. Got my rebate in 5 weeks.", "comment_zh": "TheBestDeal 速度真係快，5個星期就收到回贈。"},
            {"user": "FinanceProHK", "rating": 4, "comment_en": "Comparisons here saved me HK$400 today.", "comment_zh": "喺度對比完真係慳咗$400。"}
        ]
    },
    {
        "id": "amex-explorer",
        "category": "credit-cards",
        "name_en": "Amex Explorer Card",
        "name_zh": "美國運通 Explorer 信用卡",
        "specs": {"annualFee": "1st Year Free", "baseReward": "HK$3 = 1 Mile", "type": "Miles", "minIncome": "HK$300k"},
        "offers": {
            "thebestdeal": {"bank_reward": 3000, "extra_options": [{"value": 1500, "label": "Exclusive Tech Gift"}, {"value": 2000, "label": "Luxury Hotel Voucher"}], "process_time": "4-6 Weeks", "requirement": "HK$5,000 Spend", "offer_url": "https://thebestdeal.asia/#/products?product_type=credit_card"},
            "moneyhero": {"bank_reward": 3000, "extra_options": [{"value": 500, "label": "AirPods Pro"}], "process_time": "12-16 Weeks", "requirement": "HK$5,000 Spend", "offer_url": "https://www.moneyhero.com.hk/zh/credit-card/all"},
            "moneysmart": {"bank_reward": 3000, "extra_options": [{"value": 800, "label": "iPad (9th Gen)"}, {"value": 700, "label": "Dyson Supersonic"}], "process_time": "12 Weeks", "requirement": "HK$5,000 Spend", "offer_url": "https://www.moneysmart.hk/zh-hk/credit-cards"},
            "mrmiles": {"bank_reward": 3000, "extra_options": [{"value": 1000, "label": "AM Miles Booster"}], "process_time": "10 Weeks", "requirement": "HK$5,000 Spend", "offer_url": "https://www.mrmiles.hk/"},
            "flyformiles": {"bank_reward": 3000, "extra_options": [{"value": 1200, "label": "Direct Cash"}], "process_time": "10 Weeks", "requirement": "HK$5,000 Spend", "offer_url": "https://flyformiles.hk/#"},
        },
        "reviews": [
            {"user": "Wing_Chan", "rating": 5, "comment_en": "Highest reward found here. Don't go straight to bank.", "comment_zh": "呢度搵到最高回贈，千祈唔好直接去銀行申請。"},
            {"user": "TravelLover_HK", "rating": 5, "comment_en": "Verification actually works. Data is live.", "comment_zh": "數據真係準，即時更新。"}
        ]
    },
    {
        "id": "scb-loan",
        "category": "loans",
        "name_en": "SCB Personal Loan",
        "name_zh": "渣打分期貸款",
        "specs": {"apr": "1.85% - 4.5%", "maxTerm": "60 Months", "minAmount": "HK$5,000"},
        "offers": {
            "thebestdeal": {"bank_reward": 0, "extra_options": [{"value": 3500, "label": "Cash Rebate"}, {"value": 4000, "label": "High-end Smartphone"}], "process_time": "2-4 Weeks", "requirement": "Drawdown > HK$100k", "offer_url": "https://thebestdeal.asia/"},
            "moneyhero": {"bank_reward": 0, "extra_options": [{"value": 2000, "label": "E-Coupon"}], "process_time": "8-12 Weeks", "requirement": "Drawdown > HK$100k", "offer_url": "https://www.moneyhero.com.hk/"},
            "moneysmart": {"bank_reward": 0, "extra_options": [{"value": 1500, "label": "Smart Points"}], "process_time": "10 Weeks", "requirement": "Drawdown > HK$100k", "offer_url": "https://www.moneysmart.hk/"},
            "hongkongcard": {"bank_reward": 0, "extra_options": [{"value": 3000, "label": "Coupon"}], "process_time": "6-8 Weeks", "requirement": "Drawdown > HK$100k", "offer_url": "https://www.hongkongcard.com/"},
        },
        "reviews": [
            {"user": "LoanCompareExpert", "rating": 4, "comment_en": "Smooth application. The cash rebate from TBD was exactly as shown.", "comment_zh": "申請過程順暢。TBD 個現金回贈同呢度標嘅一樣。"}
        ]
    },
    {
        "id": "livi-bank",
        "category": "bank-accounts",
        "name_en": "livi Bank Savings",
        "name_zh": "livi Bank 儲蓄戶口",
        "specs": {"interest": "1% - 3% p.a.", "minBalance": "HK$0", "accountType": "Virtual Bank"},
        "offers": {
            "thebestdeal": {"bank_reward": 200, "extra_options": [{"value": 300, "label": "Startup Bonus"}, {"value": 350, "label": "Referral Credit"}], "process_time": "Instant", "requirement": "Account Opening", "offer_url": "https://thebestdeal.asia/"},
            "moneyhero": {"bank_reward": 200, "extra_options": [{"value": 100, "label": "Cashback"}], "process_time": "4 Weeks", "requirement": "Account Opening", "offer_url": "https://www.moneyhero.com.hk/"},
            "moneysmart": {"bank_reward": 200, "extra_options": [{"value": 150, "label": "HKTVmall Credit"}], "process_time": "4 Weeks", "requirement": "Account Opening", "offer_url": "https://www.moneysmart.hk/"},
            "flyformiles": {"bank_reward": 200, "extra_options": [{"value": 250, "label": "Cash"}], "process_time": "4 Weeks", "requirement": "Account Opening", "offer_url": "https://flyformiles.hk/#"},
        },
        "reviews": [
            {"user": "VBank_Fan", "rating": 5, "comment_en": "Instant reward from TBD is a game changer.", "comment_zh": "TBD 即時俾獎賞真係無敵。"}
        ]
    },
    {
        "id": "tiger",
        "category": "securities",
        "name_en": "Tiger Brokers",
        "name_zh": "老虎證券",
        "specs": {"commission": "US$0 (Promo)", "market": "HK/US Stocks", "minDeposit": "HK$10,000"},
        "offers": {
            "thebestdeal": {"bank_reward": 800, "extra_options": [{"value": 500, "label": "Stock Voucher"}, {"value": 600, "label": "Trade Subsidy"}], "process_time": "2-3 Weeks", "requirement": "Deposit HK$10k", "offer_url": "https://thebestdeal.asia/"},
            "moneyhero": {"bank_reward": 800, "extra_options": [{"value": 200, "label": "Stock Voucher"}], "process_time": "6-8 Weeks", "requirement": "Deposit HK$10k", "offer_url": "https://www.moneyhero.com.hk/"},
            "moneysmart": {"bank_reward": 800, "extra_options": [{"value": 300, "label": "Cash Rebate"}], "process_time": "6-8 Weeks", "requirement": "Deposit HK$10k", "offer_url": "https://www.moneysmart.hk/"},
            "hongkongcard": {"bank_reward": 800, "extra_options": [{"value": 150, "label": "Market Gift"}], "process_time": "4-6 Weeks", "requirement": "Deposit HK$10k", "offer_url": "https://www.hongkongcard.com/"},
            "mrmiles": {"bank_reward": 800, "extra_options": [{"value": 400, "label": "Market Points"}], "process_time": "4-6 Weeks", "requirement": "Deposit HK$10k", "offer_url": "https://www.mrmiles.hk/"},
            "flyformiles": {"bank_reward": 800, "extra_options": [{"value": 350, "label": "Cash"}], "process_time": "4-6 Weeks", "requirement": "Deposit HK$10k", "offer_url": "https://flyformiles.hk/#"},
        },
        "reviews": [
            {"user": "Investor_Z", "rating": 4, "comment_en": "Best entry point for Tiger.", "comment_zh": "開老虎戶口係呢度最抵。"}
        ]
    },
    {
        "id": "scb-cathay",
        "category": "credit-cards",
        "name_en": "Standard Chartered Cathay Mastercard",
        "name_zh": "渣打國泰 Mastercard",
        "specs": {"annualFee": "2,000 HKD", "baseReward": "HK$6 = 1 Asia Mile", "type": "Miles", "minIncome": "HK$240k"},
        "offers": {"moneyhero": {"bank_reward": 0, "extra_options": [], "process_time": "—", "requirement": "—", "offer_url": "https://www.moneyhero.com.hk/zh/credit-card/products/standard-chartered-cathay-mastercard"}},
        "reviews": []
    },
    {
        "id": "dbs-eminent",
        "category": "credit-cards",
        "name_en": "DBS Eminent Visa Platinum Card",
        "name_zh": "星展 Eminent Visa 白金卡",
        "specs": {"annualFee": "1,800 HKD", "baseReward": "5% Online", "type": "Cashback", "minIncome": "HK$150k"},
        "offers": {"moneyhero": {"bank_reward": 0, "extra_options": [], "process_time": "—", "requirement": "—", "offer_url": "https://www.moneyhero.com.hk/zh/credit-card/products/dbs-eminent-visa-platinum-card"}},
        "reviews": []
    },
    {
        "id": "dbs-black",
        "category": "credit-cards",
        "name_en": "DBS Black World Mastercard",
        "name_zh": "星展 Black World Mastercard",
        "specs": {"annualFee": "2,000 HKD", "baseReward": "HK$6 = 1 DBS Point", "type": "Points", "minIncome": "HK$240k"},
        "offers": {"moneyhero": {"bank_reward": 0, "extra_options": [], "process_time": "—", "requirement": "—", "offer_url": "https://www.moneyhero.com.hk/zh/credit-card/products/dbs-black-world-mastercard"}},
        "reviews": []
    },
    {
        "id": "scb-smart",
        "category": "credit-cards",
        "name_en": "Standard Chartered Smart Credit Card",
        "name_zh": "渣打 Smart 信用卡",
        "specs": {"annualFee": "1,200 HKD", "baseReward": "5% Mobile Payment", "type": "Cashback", "minIncome": "HK$120k"},
        "offers": {"moneyhero": {"bank_reward": 0, "extra_options": [], "process_time": "—", "requirement": "—", "offer_url": "https://www.moneyhero.com.hk/zh/credit-card/products/standard-chartered-smart-credit-card"}},
        "reviews": []
    },
    {
        "id": "cncbi-motion",
        "category": "credit-cards",
        "name_en": "CNCBI Motion Credit Card",
        "name_zh": "中信銀行國際 Motion 信用卡",
        "specs": {"annualFee": "1,800 HKD", "baseReward": "6% Dining", "type": "Cashback", "minIncome": "HK$150k"},
        "offers": {"moneyhero": {"bank_reward": 0, "extra_options": [], "process_time": "—", "requirement": "—", "offer_url": "https://www.moneyhero.com.hk/zh/credit-card/products/cncbi-motion-credit-card"}},
        "reviews": []
    },
    {
        "id": "cncbi-gba",
        "category": "credit-cards",
        "name_en": "CNCBI GBA Dual Currency Credit Card",
        "name_zh": "中信銀行國際大灣區雙幣信用卡",
        "specs": {"annualFee": "Waived", "baseReward": "HK$4 = 1 Mile", "type": "Miles", "minIncome": "HK$120k"},
        "offers": {"moneyhero": {"bank_reward": 0, "extra_options": [], "process_time": "—", "requirement": "—", "offer_url": "https://www.moneyhero.com.hk/zh/credit-card/products/cncbi-gba-dual-currency-credit-card"}},
        "reviews": []
    },
    {
        "id": "amex-platinum",
        "category": "credit-cards",
        "name_en": "The Platinum Card",
        "name_zh": "美國運通白金卡",
        "specs": {"annualFee": "9,500 HKD", "baseReward": "HK$6 = 1 MR Point", "type": "Premium", "minIncome": "HK$600k"},
        "offers": {"moneyhero": {"bank_reward": 0, "extra_options": [], "process_time": "—", "requirement": "—", "offer_url": "https://www.moneyhero.com.hk/zh/credit-card/products/the-platinum-card"}},
        "reviews": []
    },
    {
        "id": "scb-simply-cash",
        "category": "credit-cards",
        "name_en": "Standard Chartered Simply Cash Visa",
        "name_zh": "渣打 Simply Cash Visa 卡",
        "specs": {"annualFee": "Waived", "baseReward": "1.5% All Spend", "type": "Cashback", "minIncome": "HK$120k"},
        "offers": {"moneyhero": {"bank_reward": 0, "extra_options": [], "process_time": "—", "requirement": "—", "offer_url": "https://www.moneyhero.com.hk/zh/credit-card/products/standard-chartered-simply-cash-visa"}},
        "reviews": []
    },
    {
        "id": "hang-seng-mmpower",
        "category": "credit-cards",
        "name_en": "Hang Seng MMPOWER World Mastercard",
        "name_zh": "恒生 MMPOWER World Mastercard",
        "specs": {"annualFee": "1,800 HKD", "baseReward": "5% Online + Foreign", "type": "Cashback", "minIncome": "HK$120k"},
        "offers": {"moneyhero": {"bank_reward": 0, "extra_options": [], "process_time": "—", "requirement": "—", "offer_url": "https://www.moneyhero.com.hk/zh/credit-card/products/hang-seng-mmpower-world-mastercard"}},
        "reviews": []
    },
    {
        "id": "hang-seng-travel",
        "category": "credit-cards",
        "name_en": "Hang Seng Travel Visa Signature Card",
        "name_zh": "恒生 Travel Visa Signature 卡",
        "specs": {"annualFee": "2,200 HKD", "baseReward": "HK$4 = 1 Mile", "type": "Miles", "minIncome": "HK$240k"},
        "offers": {"moneyhero": {"bank_reward": 0, "extra_options": [], "process_time": "—", "requirement": "—", "offer_url": "https://www.moneyhero.com.hk/zh/credit-card/products/hang-seng-travel-visa-signature-card"}},
        "reviews": []
    },
    {
        "id": "primecredit-earnmore",
        "category": "credit-cards",
        "name_en": "PrimeCredit EarnMORE UnionPay Diamond Card",
        "name_zh": "安信 EarnMORE 銀聯鑽石卡",
        "specs": {"annualFee": "Waived", "baseReward": "2% All Spend", "type": "Cashback", "minIncome": "HK$0"},
        "offers": {"moneyhero": {"bank_reward": 0, "extra_options": [], "process_time": "—", "requirement": "—", "offer_url": "https://www.moneyhero.com.hk/zh/credit-card/products/primecredit-earnmore-unionpay-diamond-card"}},
        "reviews": []
    },
    {
        "id": "primecredit-wewa",
        "category": "credit-cards",
        "name_en": "PrimeCredit WeWa Visa Signature Card",
        "name_zh": "安信 WeWa Visa Signature 卡",
        "specs": {"annualFee": "Waived", "baseReward": "4% Selected Categories", "type": "Cashback", "minIncome": "HK$0"},
        "offers": {"moneyhero": {"bank_reward": 0, "extra_options": [], "process_time": "—", "requirement": "—", "offer_url": "https://www.moneyhero.com.hk/zh/credit-card/products/primecredit-wewa-visa-signature-card"}},
        "reviews": []
    },
    {
        "id": "boc-chill",
        "category": "credit-cards",
        "name_en": "BOC Chill Platinum Card",
        "name_zh": "中銀 Chill 白金卡",
        "specs": {"annualFee": "Waived", "baseReward": "10% Selected Merchants", "type": "Cashback", "minIncome": "HK$120k"},
        "offers": {"moneyhero": {"bank_reward": 0, "extra_options": [], "process_time": "—", "requirement": "—", "offer_url": "https://www.moneyhero.com.hk/zh/credit-card/products/boc-chill-platinum-card"}},
        "reviews": []
    },
    {
        "id": "boc-bliss",
        "category": "credit-cards",
        "name_en": "BOC Bliss Card",
        "name_zh": "中銀 Bliss 卡",
        "specs": {"annualFee": "Waived", "baseReward": "5% Online", "type": "Cashback", "minIncome": "HK$120k"},
        "offers": {"moneyhero": {"bank_reward": 0, "extra_options": [], "process_time": "—", "requirement": "—", "offer_url": "https://www.moneyhero.com.hk/zh/credit-card/products/boc-bliss-card"}},
        "reviews": []
    },
    {
        "id": "sim-credit-card",
        "category": "credit-cards",
        "name_en": "SIM Credit Card",
        "name_zh": "SIM 信用卡",
        "specs": {"annualFee": "Waived", "baseReward": "8% Online", "type": "Cashback", "minIncome": "HK$0"},
        "offers": {"moneyhero": {"bank_reward": 0, "extra_options": [], "process_time": "—", "requirement": "—", "offer_url": "https://www.moneyhero.com.hk/zh/credit-card/products/sim-credit-card"}},
        "reviews": []
    },
    {
        "id": "agoda",
        "category": "cashback",
        "name_en": "Agoda",
        "name_zh": "Agoda 雅高達",
        "specs": {"category": "Travel", "trackingTime": "3 days", "payoutTime": "60-90 Days"},
        "offers": {
            "hktvmall": {"bank_reward": 0, "extra_options": [{"value": 6.0, "label": "Base Rebate"}], "process_time": "60-90 Days", "requirement": "Any booking", "offer_url": "https://www.hktvmall.com/"},
            "shopback": {"bank_reward": 0, "extra_options": [{"value": 7.0, "label": "App Only Promo"}, {"value": 5.0, "label": "Desktop Rate"}], "process_time": "60-120 Days", "requirement": "App booking only", "offer_url": "https://www.shopback.com.hk/"},
        },
        "reviews": [
            {"user": "HotelFinder", "rating": 4, "comment_en": "Shopback rate is higher but tracking is slow.", "comment_zh": "Shopback 回贈高啲，但係追蹤比較慢。"}
        ]
    },
]

# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format=LOG_FORMAT,
    handlers=[
        logging.StreamHandler(sys.stdout),
    ]
)
logger = logging.getLogger(__name__)


@dataclass
class Product:
    """产品数据类"""
    id: str
    category: str
    name_en: str
    name_zh: str
    specs: Dict = field(default_factory=dict)
    offers: Dict = field(default_factory=dict)
    reviews: List = field(default_factory=list)


class SimpleFetcher:
    """轻量级 HTTP 客户端（替代 requests）"""
    
    USER_AGENT = (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )
    
    @classmethod
    def fetch(cls, url: str, timeout: int = 30) -> str:
        """获取网页内容"""
        req = Request(
            url,
            headers={
                "User-Agent": cls.USER_AGENT,
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Accept-Language": "zh-HK,zh;q=0.9,en;q=0.8",
            }
        )
        
        try:
            with urlopen(req, timeout=timeout) as resp:
                return resp.read().decode("utf-8", errors="replace")
        except HTTPError as e:
            logger.error(f"HTTP Error {e.code}: {e.reason}")
            raise
        except URLError as e:
            logger.error(f"URL Error: {e.reason}")
            raise


class ProductMatcher:
    """跨平台产品名称匹配器"""
    
    # 银行/发卡机构关键词
    BRAND_KEYWORDS = {
        "citi": ["citi", "citibank", "花旗"],
        "amex": ["amex", "american express", "美國運通", "美国运通"],
        "scb": ["standard chartered", "scb", "渣打"],
        "hsbc": ["hsbc", "滙豐", "汇丰"],
        "dbs": ["dbs", "星展"],
        "boc": ["boc", "bank of china", "中銀", "中银"],
        "cncbi": ["cncbi", "南洋商業", "南洋商业"],
        "hang-seng": ["hang seng", "恒生"],
        "primecredit": ["primecredit", "安信"],
        "livi": ["livi"],
        "tiger": ["tiger", "老虎"],
        "agoda": ["agoda", "雅高達"],
    }
    
    # 产品系列关键词
    SERIES_KEYWORDS = {
        "cashback": ["cashback", "cash back", "現金回贈"],
        "explorer": ["explorer"],
        "premiermiles": ["premiermiles", "premier miles"],
        "rewards": ["rewards"],
        "prestige": ["prestige"],
        "smart": ["smart"],
        "motion": ["motion"],
        "gba": ["gba", "大灣區", "大湾区"],
        "earnmore": ["earnmore", "earn more"],
        "wewa": ["wewa"],
        "chill": ["chill"],
        "bliss": ["bliss"],
        "mmpower": ["mmpower", "mmpower"],
        "travel": ["travel", "旅遊", "旅游"],
        "sim": ["sim"],
    }
    
    @classmethod
    def normalize(cls, name: str) -> str:
        """清洗名称"""
        return name.lower().strip().replace("  ", " ")
    
    @classmethod
    def extract_keywords(cls, name: str) -> Tuple[str, str]:
        """从名称提取品牌和系列"""
        norm = cls.normalize(name)
        
        brand = ""
        for b_id, keywords in cls.BRAND_KEYWORDS.items():
            for kw in keywords:
                if kw in norm:
                    brand = b_id
                    break
            if brand:
                break
        
        series = ""
        for s_id, keywords in cls.SERIES_KEYWORDS.items():
            for kw in keywords:
                if kw in norm:
                    series = s_id
                    break
            if series:
                break
        
        return brand, series
    
    @classmethod
    def match(cls, name: str) -> Optional[str]:
        """匹配到标准化产品 ID，失败返回 None"""
        brand, series = cls.extract_keywords(name)
        if brand and series:
            return f"{brand}-{series}"
        if brand:
            # 尝试用品牌+整个名称的哈希作为 ID
            return f"{brand}-{re.sub(r'[^a-z0-9]', '-', cls.normalize(name))}"
        return None
    
    @classmethod
    def find_static_match(cls, name: str) -> Optional[Dict]:
        """从静态种子中查找最匹配的产品"""
        norm = cls.normalize(name)
        best_match = None
        best_score = 0
        
        for static in STATIC_PRODUCTS:
            score = 0
            for key in ["name_en", "name_zh"]:
                static_norm = cls.normalize(static.get(key, ""))
                if static_norm == norm:
                    score = 100  # 完全匹配
                    break
                # 计算共同词比例
                static_words = set(static_norm.split())
                name_words = set(norm.split())
                common = static_words & name_words
                if common:
                    score = max(score, len(common) * 10)
            
            # 关键词匹配加分
            brand, series = cls.extract_keywords(name)
            static_brand, static_series = cls.extract_keywords(static["name_en"])
            if brand and brand == static_brand:
                score += 20
            if series and series == static_series:
                score += 30
            
            if score > best_score:
                best_score = score
                best_match = static
        
        return best_match if best_score >= 30 else None


class BaseScraper:
    """爬虫基类"""
    PLATFORM = ""
    
    def scrape(self, html: str) -> List[Product]:
        """子类必须实现"""
        raise NotImplementedError
    
    def _create_product(self, name: str, url: str, specs: Dict = None) -> Product:
        """创建标准化产品"""
        matched = ProductMatcher.find_static_match(name)
        
        if matched:
            product_id = matched["id"]
            name_zh = matched.get("name_zh", name)
            base_specs = dict(matched.get("specs", {}))
        else:
            auto_id = ProductMatcher.match(name)
            product_id = auto_id or re.sub(r"[^a-z0-9]", "-", name.lower()).strip("-")
            name_zh = name
            base_specs = {}
        
        if specs:
            base_specs.update(specs)
        
        return Product(
            id=product_id,
            category="credit-cards",
            name_en=name,
            name_zh=name_zh,
            specs=base_specs,
            offers={}
        )


class MoneyHeroScraper(BaseScraper):
    """MoneyHero 爬虫"""
    PLATFORM = "moneyhero"
    BASE_URL = "https://www.moneyhero.com.hk"
    
    PRODUCT_PATTERN = re.compile(
        r'href="(/zh/credit-card/products/([a-z0-9-]+))"',
        re.IGNORECASE
    )
    APPLY_PATTERN = re.compile(r'href="/zh/apply/(\d+)"')
    
    def scrape(self, html: str) -> List[Product]:
        products = []
        seen_slugs = set()
        
        for match in self.PRODUCT_PATTERN.finditer(html):
            path, slug = match.groups()
            if slug in seen_slugs:
                continue
            seen_slugs.add(slug)
            
            name = self._slug_to_name(slug)
            specs = {"productUrl": f"{self.BASE_URL}{path}"}
            
            product = self._create_product(name, f"{self.BASE_URL}{path}", specs)
            product.specs["applyUrl"] = f"{self.BASE_URL}/zh/apply/PLACEHOLDER"
            products.append(product)
        
        # 关联 apply ID
        apply_ids = self.APPLY_PATTERN.findall(html)
        for i, product in enumerate(products):
            if i < len(apply_ids):
                apply_id = apply_ids[i]
                product.specs["applyId"] = apply_id
                product.specs["applyUrl"] = f"{self.BASE_URL}/zh/apply/{apply_id}"
        
        logger.info(f"Extracted {len(products)} products from MoneyHero")
        return products
    
    def _slug_to_name(self, slug: str) -> str:
        words = slug.replace("-", " ").split()
        return " ".join(word.capitalize() for word in words)


class TheBestDealScraper(BaseScraper):
    """TheBestDeal 爬虫"""
    PLATFORM = "thebestdeal"
    BASE_URL = "https://thebestdeal.asia"
    
    def scrape(self, html: str) -> List[Product]:
        products = []
        # TheBestDeal 是 SPA/JS 渲染，纯 HTML 中难以提取具体产品
        # 尝试从 JSON 数据或 meta 标签中提取
        
        # 模式1：尝试匹配产品链接
        card_patterns = [
            re.compile(r'["\']([^"\']*#/products/[^"\']*)["\']', re.IGNORECASE),
            re.compile(r'href="(/products/[^"]+)"', re.IGNORECASE),
        ]
        
        seen = set()
        for pattern in card_patterns:
            for match in pattern.finditer(html):
                url = match.group(1)
                if url in seen or "product_type=credit_card" in url:
                    continue
                seen.add(url)
                # 尝试从 URL 提取产品名称
                slug = url.split("/")[-1].split("?")[0]
                if slug and slug != "products":
                    name = slug.replace("-", " ").title()
                    products.append(self._create_product(
                        name,
                        f"{self.BASE_URL}{url}" if url.startswith("/") else url,
                        {"productUrl": url}
                    ))
        
        logger.info(f"Extracted {len(products)} products from TheBestDeal")
        return products


class MoneySmartScraper(BaseScraper):
    """MoneySmart 爬虫"""
    PLATFORM = "moneysmart"
    BASE_URL = "https://www.moneysmart.hk"
    
    # 匹配信用卡产品链接和名称
    CARD_PATTERN = re.compile(
        r'href="(/zh-hk/credit-cards/[^"]+)"[^>]*>([^<]+)</a>',
        re.IGNORECASE
    )
    NAME_PATTERN = re.compile(
        r'<h[1-6][^>]*>([^<]*(?:信用卡|Credit Card|Card)[^<]*)</h[1-6]>',
        re.IGNORECASE
    )
    
    def scrape(self, html: str) -> List[Product]:
        products = []
        seen = set()
        
        # 从产品链接提取
        for match in self.CARD_PATTERN.finditer(html):
            path, raw_name = match.groups()
            name = raw_name.strip()
            if not name or len(name) < 3:
                continue
            if name in seen:
                continue
            seen.add(name)
            
            url = f"{self.BASE_URL}{path}" if path.startswith("/") else path
            product = self._create_product(name, url, {"productUrl": url})
            products.append(product)
        
        # 如果链接解析不到，尝试从标题提取
        if not products:
            for match in self.NAME_PATTERN.finditer(html):
                name = match.group(1).strip()
                if name and name not in seen:
                    seen.add(name)
                    product = self._create_product(
                        name,
                        "https://www.moneysmart.hk/zh-hk/credit-cards",
                        {}
                    )
                    products.append(product)
        
        logger.info(f"Extracted {len(products)} products from MoneySmart")
        return products


class HongKongCardScraper(BaseScraper):
    """HongKongCard 爬虫"""
    PLATFORM = "hongkongcard"
    BASE_URL = "https://www.hongkongcard.com"
    
    CARD_PATTERN = re.compile(
        r'href="(/cards/[^"]+)"[^>]*>([^<]+)</a>',
        re.IGNORECASE
    )
    
    def scrape(self, html: str) -> List[Product]:
        products = []
        seen = set()
        
        for match in self.CARD_PATTERN.finditer(html):
            path, raw_name = match.groups()
            name = raw_name.strip()
            if not name or len(name) < 3 or name.lower() in ["cards", "信用卡"]:
                continue
            if name in seen:
                continue
            seen.add(name)
            
            url = f"{self.BASE_URL}{path}"
            product = self._create_product(name, url, {"productUrl": url})
            products.append(product)
        
        logger.info(f"Extracted {len(products)} products from HongKongCard")
        return products


class MrMilesScraper(BaseScraper):
    """MrMiles 爬虫"""
    PLATFORM = "mrmiles"
    BASE_URL = "https://www.mrmiles.hk"
    
    CARD_PATTERN = re.compile(
        r'href="(/[^"]*(?:card|信用卡|credit)[^"]*)"[^>]*>([^<]+)</a>',
        re.IGNORECASE
    )
    
    def scrape(self, html: str) -> List[Product]:
        products = []
        seen = set()
        
        for match in self.CARD_PATTERN.finditer(html):
            path, raw_name = match.groups()
            name = raw_name.strip()
            if not name or len(name) < 3:
                continue
            if name in seen:
                continue
            seen.add(name)
            
            url = f"{self.BASE_URL}{path}" if path.startswith("/") else path
            product = self._create_product(name, url, {"productUrl": url})
            products.append(product)
        
        logger.info(f"Extracted {len(products)} products from MrMiles")
        return products


class FlyForMilesScraper(BaseScraper):
    """FlyForMiles 爬虫"""
    PLATFORM = "flyformiles"
    BASE_URL = "https://flyformiles.hk"
    
    CARD_PATTERN = re.compile(
        r'href="(/[^"]*(?:card|信用卡|credit)[^"]*)"[^>]*>([^<]+)</a>',
        re.IGNORECASE
    )
    
    def scrape(self, html: str) -> List[Product]:
        products = []
        seen = set()
        
        for match in self.CARD_PATTERN.finditer(html):
            path, raw_name = match.groups()
            name = raw_name.strip()
            if not name or len(name) < 3:
                continue
            if name in seen:
                continue
            seen.add(name)
            
            url = f"{self.BASE_URL}{path}" if path.startswith("/") else path
            product = self._create_product(name, url, {"productUrl": url})
            products.append(product)
        
        logger.info(f"Extracted {len(products)} products from FlyForMiles")
        return products


class JsonDB:
    """JSON 文件数据库"""
    
    def __init__(self, db_path: Path):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
    
    def load(self) -> Dict:
        if not self.db_path.exists():
            return self._create_empty()
        try:
            with open(self.db_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON: {e}")
            return self._create_empty()
    
    def save(self, data: Dict, backup: bool = True):
        if backup and self.db_path.exists():
            self._backup()
        data["last_updated"] = datetime.now().isoformat()
        temp_path = self.db_path.with_suffix(".tmp")
        with open(temp_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        temp_path.replace(self.db_path)
        logger.info(f"Database saved: {self.db_path}")
    
    def _backup(self):
        backup_dir = self.db_path.parent / "backups"
        backup_dir.mkdir(exist_ok=True)
        date_str = datetime.now().strftime("%Y-%m-%d")
        backup_path = backup_dir / f"db-{date_str}.json"
        import shutil
        shutil.copy2(self.db_path, backup_path)
        self._cleanup_old_backups(backup_dir, days=7)
    
    def _cleanup_old_backups(self, backup_dir: Path, days: int):
        cutoff = datetime.now().timestamp() - (days * 86400)
        for file in backup_dir.glob("db-*.json"):
            if file.stat().st_mtime < cutoff:
                file.unlink()
                logger.debug(f"Removed old backup: {file}")
    
    def _create_empty(self) -> Dict:
        return {
            "version": "1.0",
            "last_updated": datetime.now().isoformat(),
            "metadata": {
                "total_products": 0,
                "total_offers": 0,
                "platforms": list(PLATFORMS.keys())
            },
            "products": [],
            "platforms": [
                {
                    "id": pid,
                    "name": config["name"],
                    "color": config["color"],
                    "icon": config["icon"],
                }
                for pid, config in PLATFORMS.items()
            ],
            "crawl_logs": []
        }
    
    def _find_existing_product(self, data: Dict, prod: Product) -> Optional[Dict]:
        """查找已有产品：先精确匹配 ID，再关键词匹配，最后严格模糊匹配"""
        # 1. 精确 ID 匹配
        for p in data["products"]:
            if p["id"] == prod.id:
                return p
        
        # 2. 关键词匹配（品牌 + 系列）
        brand, series = ProductMatcher.extract_keywords(prod.name_en)
        if brand and series:
            for p in data["products"]:
                p_brand, p_series = ProductMatcher.extract_keywords(p["name_en"])
                if brand == p_brand and series == p_series:
                    return p
        
        # 3. 严格模糊匹配：要求双方都有品牌词，且共同词 >= 60%
        if brand:
            norm = ProductMatcher.normalize(prod.name_en)
            words = set(norm.split())
            for p in data["products"]:
                p_brand, _ = ProductMatcher.extract_keywords(p["name_en"])
                # 只匹配同样有品牌关键词的产品，避免被泛化占位产品吸收
                if not p_brand:
                    continue
                p_norm = ProductMatcher.normalize(p["name_en"])
                p_words = set(p_norm.split())
                if len(p_words) > 0 and len(words) > 0:
                    common = words & p_words
                    if len(common) >= max(2, len(words) * 0.6) and len(common) >= len(p_words) * 0.6:
                        return p
        
        return None
    
    def update_products(self, platform: str, products: List[Product]):
        """更新产品数据，支持多平台聚合与去重"""
        data = self.load()
        
        for prod in products:
            # 查找或创建产品（支持 ID + 名称模糊匹配）
            existing = self._find_existing_product(data, prod)
            
            # 尝试匹配静态种子获取平台专属 specs
            matched = ProductMatcher.find_static_match(prod.name_en)
            platform_specs = dict(prod.specs)
            if matched and platform in matched.get("offers", {}):
                # 复制静态种子的基准 specs 作为该平台 specs
                base_specs = {k: v for k, v in matched["specs"].items()}
                base_specs.update(platform_specs)
                platform_specs = base_specs
            
            # 构建 offer（包含平台专属 specs）
            offer = {
                "platform": platform,
                "bank_reward": 0,
                "extra_options": [],
                "process_time": "—",
                "requirement": "—",
                "offer_url": prod.specs.get("productUrl") or prod.specs.get("applyUrl", ""),
                "specs": platform_specs,
                "crawled_at": datetime.now().isoformat()
            }
            
            if existing:
                # 更新现有产品的 offers
                existing["offers"][platform] = offer
                # 合并产品级 specs（保留已有，补充缺失）
                for key, value in prod.specs.items():
                    if key not in existing["specs"]:
                        existing["specs"][key] = value
                # 补充 reviews
                if not existing.get("reviews") and prod.reviews:
                    existing["reviews"] = prod.reviews
                # 如果匹配到了不同 ID 的变体，记录日志
                if existing["id"] != prod.id:
                    logger.info(f"Merged {prod.id} into existing {existing['id']}")
            else:
                # 创建新产品
                new_product = {
                    "id": prod.id,
                    "category": prod.category,
                    "name_en": prod.name_en,
                    "name_zh": prod.name_zh,
                    "specs": prod.specs,
                    "offers": {platform: offer},
                    "reviews": prod.reviews
                }
                data["products"].append(new_product)
        
        # 更新元数据
        data["metadata"]["total_products"] = len(data["products"])
        data["metadata"]["total_offers"] = sum(
            len(p.get("offers", {})) for p in data["products"]
        )
        
        self.save(data)
        logger.info(f"Updated {len(products)} products for {platform}")


def seed_static_data(db: JsonDB):
    """将静态种子数据写入数据库"""
    data = db.load()
    
    if not data["products"]:
        data["products"] = STATIC_PRODUCTS
        logger.info(f"Seeded {len(STATIC_PRODUCTS)} static products")
    else:
        existing_ids = {p["id"] for p in data["products"]}
        for prod in STATIC_PRODUCTS:
            if prod["id"] not in existing_ids:
                data["products"].append(prod)
                logger.info(f"Added missing static product: {prod['id']}")
    
    data["metadata"]["total_products"] = len(data["products"])
    data["metadata"]["total_offers"] = sum(
        len(p.get("offers", {})) for p in data["products"]
    )
    
    db.save(data, backup=False)


def crawl_platform(platform_id: str, db: JsonDB) -> bool:
    """爬取指定平台"""
    config = PLATFORMS.get(platform_id)
    if not config:
        logger.error(f"Unknown platform: {platform_id}")
        return False
    
    logger.info(f"Crawling {config['name']}...")
    
    scraper_map = {
        "moneyhero": MoneyHeroScraper,
        "thebestdeal": TheBestDealScraper,
        "moneysmart": MoneySmartScraper,
        "hongkongcard": HongKongCardScraper,
        "mrmiles": MrMilesScraper,
        "flyformiles": FlyForMilesScraper,
    }
    
    scraper_cls = scraper_map.get(platform_id)
    if not scraper_cls:
        logger.warning(f"No scraper implemented for {platform_id}")
        return False
    
    try:
        html = SimpleFetcher.fetch(config["url"])
        logger.info(f"Fetched {len(html)} bytes")
        
        scraper = scraper_cls()
        products = scraper.scrape(html)
        
        db.update_products(platform_id, products)
        
        log_entry = {
            "platform": platform_id,
            "status": "success",
            "items_count": len(products),
            "started_at": datetime.now().isoformat(),
            "completed_at": datetime.now().isoformat()
        }
        
        data = db.load()
        data["crawl_logs"].append(log_entry)
        db.save(data, backup=False)
        
        logger.info(f"✓ {config['name']}: {len(products)} products")
        return True
        
    except Exception as e:
        logger.error(f"✗ {config['name']}: {e}")
        
        log_entry = {
            "platform": platform_id,
            "status": "failed",
            "error": str(e),
            "completed_at": datetime.now().isoformat()
        }
        
        data = db.load()
        data["crawl_logs"].append(log_entry)
        db.save(data, backup=False)
        
        return False


def main():
    parser = argparse.ArgumentParser(description="Deal on Deal 多平台聚合爬虫")
    parser.add_argument("--platform", default="all", help="平台 ID (默认: all)")
    parser.add_argument("--output", type=Path, default=DEFAULT_DATA_FILE, help="输出文件路径")
    parser.add_argument("--verbose", "-v", action="store_true", help="详细输出")
    parser.add_argument("--seed", action="store_true", help="重新写入静态种子数据")
    
    args = parser.parse_args()
    
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    db = JsonDB(args.output)
    
    if not args.output.exists():
        db.save(db._create_empty())
        logger.info(f"Created new database: {args.output}")
    
    seed_static_data(db)
    if args.seed:
        logger.info("Static data seeded successfully")
        return 0
    
    platforms = list(PLATFORMS.keys()) if args.platform == "all" else [args.platform]
    crawlable = [p for p in platforms if p in [
        "moneyhero", "thebestdeal", "moneysmart", "hongkongcard", "mrmiles", "flyformiles"
    ]]
    
    success_count = 0
    for platform_id in crawlable:
        if crawl_platform(platform_id, db):
            success_count += 1
    
    if not crawlable:
        logger.info("No crawlable platforms matched. Static data is ready.")
        return 0
    
    logger.info(f"Completed: {success_count}/{len(crawlable)} platforms")
    return 0 if success_count == len(crawlable) else 1


if __name__ == "__main__":
    sys.exit(main())
