from __future__ import annotations

import math
from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.core.errors import AppException, ErrorCode
from app.db.models import BusinessGame, User
from app.db.session import get_db
from app.schemas.common import ApiResponse

router = APIRouter(prefix="/business")

# 商铺定义：基础造价、每秒基础收益。
SHOP_TYPES = [
    {"id": "lemonade", "name": "柠檬水摊", "icon": "🍋", "base_cost": 50, "base_income": 5, "desc": "清凉好喝"},
    {"id": "icecream", "name": "冰淇淋店", "icon": "🍦", "base_cost": 200, "base_income": 15, "desc": "夏天最爱"},
    {"id": "bakery", "name": "面包房", "icon": "🍞", "base_cost": 500, "base_income": 35, "desc": "香喷喷"},
    {"id": "toyshop", "name": "玩具店", "icon": "🧸", "base_cost": 1200, "base_income": 80, "desc": "快乐天地"},
    {"id": "bookstore", "name": "书店", "icon": "📚", "base_cost": 2500, "base_income": 150, "desc": "知识宝库"},
    {"id": "cinema", "name": "电影院", "icon": "🎬", "base_cost": 5000, "base_income": 300, "desc": "大屏幕"},
    {"id": "amusement", "name": "游乐场", "icon": "🎡", "base_cost": 12000, "base_income": 600, "desc": "欢乐无限"},
    {"id": "tech", "name": "科技公司", "icon": "🚀", "base_cost": 30000, "base_income": 1500, "desc": "改变世界"},
    {"id": "space", "name": "太空站", "icon": "🛸", "base_cost": 100000, "base_income": 5000, "desc": "终极梦想"},
]
SHOP_BY_ID = {s["id"]: s for s in SHOP_TYPES}
MAX_OFFLINE_SECONDS = 8 * 3600  # 离线收益最多累计 8 小时


class BuyRequest(BaseModel):
    shop_id: str


def _income_per_second(shops: dict) -> float:
    total = 0.0
    for shop_id, level in shops.items():
        spec = SHOP_BY_ID.get(shop_id)
        if spec:
            total += spec["base_income"] * level
    return total


def _shop_cost(spec: dict, level: int) -> int:
    return math.floor(spec["base_cost"] * (1.5 ** level))


def _get_or_create(db: Session, user_id: str) -> BusinessGame:
    game = db.get(BusinessGame, user_id)
    if game is None:
        game = BusinessGame(user_id=user_id, money=100.0, total_earned=100.0, shops={}, last_tick=datetime.now(timezone.utc))
        db.add(game)
        db.commit()
        db.refresh(game)
    return game


def _apply_offline_earnings(game: BusinessGame) -> float:
    now = datetime.now(timezone.utc)
    last = game.last_tick
    if last.tzinfo is None:
        last = last.replace(tzinfo=timezone.utc)
    elapsed = min((now - last).total_seconds(), MAX_OFFLINE_SECONDS)
    earned = _income_per_second(game.shops) * max(elapsed, 0)
    if earned > 0:
        game.money += earned
        game.total_earned += earned
    game.last_tick = now
    return earned


def _state(game: BusinessGame) -> dict:
    shops = []
    for spec in SHOP_TYPES:
        level = int(game.shops.get(spec["id"], 0))
        shops.append(
            {
                "id": spec["id"],
                "name": spec["name"],
                "icon": spec["icon"],
                "desc": spec["desc"],
                "level": level,
                "income": spec["base_income"] * level,
                "next_cost": _shop_cost(spec, level),
            }
        )
    return {
        "money": math.floor(game.money),
        "total_earned": math.floor(game.total_earned),
        "income_per_second": _income_per_second(game.shops),
        "shops": shops,
    }


@router.get("/game", summary="获取经营游戏存档（含离线收益）")
def get_game(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> ApiResponse:
    game = _get_or_create(db, current_user.id)
    earned = _apply_offline_earnings(game)
    db.commit()
    data = _state(game)
    data["offline_earned"] = math.floor(earned)
    return ApiResponse(data=data)


@router.post("/game/buy", summary="购买或升级商铺")
def buy_shop(payload: BuyRequest, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> ApiResponse:
    spec = SHOP_BY_ID.get(payload.shop_id)
    if spec is None:
        raise AppException(ErrorCode.VALIDATION_ERROR, "未知的商铺类型")

    game = _get_or_create(db, current_user.id)
    _apply_offline_earnings(game)

    level = int(game.shops.get(payload.shop_id, 0))
    cost = _shop_cost(spec, level)
    if game.money < cost:
        raise AppException(ErrorCode.CONFLICT, "现金不足，再赚点钱吧")

    game.money -= cost
    shops = dict(game.shops)
    shops[payload.shop_id] = level + 1
    game.shops = shops
    db.commit()
    return ApiResponse(data=_state(game))


@router.post("/game/reset", summary="重置游戏")
def reset_game(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> ApiResponse:
    game = _get_or_create(db, current_user.id)
    game.money = 100.0
    game.total_earned = 100.0
    game.shops = {}
    game.last_tick = datetime.now(timezone.utc)
    db.commit()
    return ApiResponse(data=_state(game))
