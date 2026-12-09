"""Cross-store product and variant resolution service."""

from __future__ import annotations

import uuid
from dataclasses import dataclass

from pricepilot_ai.product_intelligence import (
    compute_product_similarity,
    extract_specifications,
    extract_variant_attributes,
    identify_product,
    score_variant_compatibility,
)
from pricepilot_data.providers.base import NormalizedOffer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.catalog import Product, Variant


@dataclass(frozen=True, slots=True)
class CrossStoreResolution:
    """Resolution outcome when matching an external store offer to canonical catalog records."""

    variant_id: uuid.UUID | None
    product_id: uuid.UUID | None
    confidence: float
    match_method: str
    extracted_specs: dict[str, object]


class CrossStoreMapper:
    """Resolves external retailer offers to existing canonical products and variants."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def resolve_offer(self, offer: NormalizedOffer) -> CrossStoreResolution:
        identity = identify_product(
            title=offer.product_title,
            brand=offer.brand_name,
            gtin=offer.gtin,
            url=offer.product_url,
        )
        offer_attrs = dict(offer.attributes) or extract_variant_attributes(offer.variant_title)
        specs = extract_specifications(
            title=offer.product_title,
            existing_specs=offer.specs,
        )

        variants = (
            await self.session.scalars(
                select(Variant).options(
                    selectinload(Variant.product).selectinload(Product.brand)
                )
            )
        ).all()

        # 1. Exact valid GTIN match
        if identity.gtin and identity.gtin_valid:
            for var in variants:
                if var.gtin and var.gtin.strip() == identity.gtin:
                    return CrossStoreResolution(
                        variant_id=var.id,
                        product_id=var.product_id,
                        confidence=1.0,
                        match_method="gtin",
                        extracted_specs=specs,
                    )

        # 2. Model number + variant compatibility
        if identity.model_numbers:
            for var in variants:
                var_models = identify_product(
                    title=var.product.title,
                    brand=var.product.brand.name if var.product.brand else None,
                ).model_numbers
                if set(identity.model_numbers) & set(var_models):
                    var_attrs = dict(var.attributes) or extract_variant_attributes(var.title)
                    compat = score_variant_compatibility(offer_attrs, var_attrs)
                    if compat.is_compatible:
                        return CrossStoreResolution(
                            variant_id=var.id,
                            product_id=var.product_id,
                            confidence=round(min(0.96, compat.confidence), 3),
                            match_method="model_variant",
                            extracted_specs=specs,
                        )

        # 3. Title/attribute similarity + variant compatibility
        best_var: Variant | None = None
        best_score = 0.0
        for var in variants:
            sim = compute_product_similarity(
                title_a=offer.product_title,
                title_b=var.product.title,
                brand_a=offer.brand_name,
                brand_b=var.product.brand.name if var.product.brand else None,
                attrs_a=offer_attrs,
                attrs_b=var.attributes,
            )
            if not sim.is_likely_same_product:
                continue
            var_attrs = dict(var.attributes) or extract_variant_attributes(var.title)
            compat = score_variant_compatibility(offer_attrs, var_attrs)
            if compat.is_compatible and sim.overall_score > best_score:
                best_score = sim.overall_score
                best_var = var

        if best_var is not None:
            return CrossStoreResolution(
                variant_id=best_var.id,
                product_id=best_var.product_id,
                confidence=round(best_score, 3),
                match_method="similarity_variant",
                extracted_specs=specs,
            )

        return CrossStoreResolution(
            variant_id=None,
            product_id=None,
            confidence=0.0,
            match_method="unmatched",
            extracted_specs=specs,
        )
