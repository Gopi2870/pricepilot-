"""Centralized ORM model imports for SQLAlchemy metadata discovery."""

from app.models.audit import AuditLog
from app.models.catalog import Brand, Category, Product, Review, Variant
from app.models.commerce import AffiliateClick, AffiliateConversion, Payment, Subscription
from app.models.intelligence import AIModelVersion, PricePrediction, Recommendation
from app.models.retail import Coupon, PriceHistory, ProductMapping, ProductPrice, Seller, Store
from app.models.tracking import Notification, PriceAlert, Wishlist, WishlistItem
from app.models.user import (
    EmailVerificationToken,
    PasswordResetToken,
    RefreshToken,
    Role,
    User,
)

__all__ = [
    "AIModelVersion",
    "AffiliateClick",
    "AffiliateConversion",
    "AuditLog",
    "Brand",
    "Category",
    "Coupon",
    "EmailVerificationToken",
    "Notification",
    "PasswordResetToken",
    "Payment",
    "PriceAlert",
    "PriceHistory",
    "PricePrediction",
    "Product",
    "ProductMapping",
    "ProductPrice",
    "Recommendation",
    "RefreshToken",
    "Review",
    "Role",
    "Seller",
    "Store",
    "Subscription",
    "User",
    "Variant",
    "Wishlist",
    "WishlistItem",
]
