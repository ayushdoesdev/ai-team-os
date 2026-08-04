"""Billing routes."""

from fastapi import APIRouter

from app.core.deps import CurrentUserId, DbSession
from app.domain.schemas import CheckoutRequest, SubscriptionResponse
from app.services import BillingService

router = APIRouter()


@router.get("/subscription", response_model=SubscriptionResponse)
async def get_subscription(
    user_id: CurrentUserId, db: DbSession
) -> SubscriptionResponse:
    sub = await BillingService(db).get_subscription(user_id)
    return SubscriptionResponse.model_validate(sub)


@router.post("/checkout")
async def create_checkout(
    payload: CheckoutRequest, user_id: CurrentUserId, db: DbSession
) -> dict:
    return await BillingService(db).create_checkout(
        user_id, payload.plan, payload.success_url, payload.cancel_url
    )
