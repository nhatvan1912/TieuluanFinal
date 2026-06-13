"""
Product Sync endpoints.
Provides inter-service API for product-service to push product data
into the AI system (Neo4j graph + FAISS vector index).

Also exposes similarity relationship management and similar-product queries.
"""

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from typing import List, Optional
from app.services.graph_service import GraphService
from app.services.vector_service import VectorService
from app.services.vocab_mapper import VocabMapper
from app.api.dependencies import verify_token

router = APIRouter(prefix="/products", tags=["Product Sync"])


# ── Schemas ──

class ProductSyncInput(BaseModel):
    """Product data received from product-service for indexing."""
    id: int = Field(..., description="Product ID from product-service")
    name: str = Field(..., description="Product name")
    description: str = Field(default="", description="Product description")
    price: float = Field(default=0, description="Product price")
    category: str = Field(default="", description="Category name")
    category_id: Optional[int] = Field(default=None, description="Category ID")


class SimilarityInput(BaseModel):
    """Create a SIMILAR edge between two products in the knowledge graph."""
    product_id_1: int
    product_id_2: int
    score: float = Field(default=1.0, ge=0.0, le=1.0)


class SimilarProduct(BaseModel):
    """A similar product returned from the graph."""
    product_id: int
    name: Optional[str] = None
    price: Optional[float] = None


# ── Endpoints ──

@router.post(
    "/sync",
    summary="Sync Product to AI System",
    description=(
        "Push a product from product-service into the AI system. "
        "The product will be indexed in both the Neo4j Knowledge Graph "
        "and the FAISS vector database for recommendation and search."
    ),
)
async def sync_product(
    product: ProductSyncInput,
    token_data: dict = Depends(verify_token),
):
    """
    Sync a single product into the AI system.

    This endpoint should be called by product-service when:
        - A new product is created
        - An existing product is updated

    The product data is indexed into:
        1. FAISS vector index (for semantic search / RAG)
        2. Neo4j knowledge graph (for relationship-based recommendations)
    """
    # 1. Add to vector index (FAISS)
    VectorService.add_product(
        product_id=product.id,
        name=product.name,
        description=product.description,
        price=product.price,
        category=product.category,
    )

    # 2. Register in VocabMapper for LSTM
    VocabMapper.add_product_id(product.id)

    # 3. Add to knowledge graph (Neo4j)
    graph_synced = GraphService.sync_product(
        product_id=product.id,
        name=product.name,
        price=product.price,
        category_id=product.category_id,
        description=product.description,
    )

    return {
        "status": "synced",
        "product_id": product.id,
        "indexed_in": {
            "vector_db": True,
            "knowledge_graph": graph_synced,
        },
    }


@router.post(
    "/sync/batch",
    summary="Batch Sync Products",
    description="Sync multiple products at once from product-service.",
)
async def sync_products_batch(
    products: List[ProductSyncInput],
    token_data: dict = Depends(verify_token),
):
    """Sync a batch of products into the AI system."""
    results = {"synced": 0, "failed": 0}

    for product in products:
        try:
            VectorService.add_product(
                product_id=product.id,
                name=product.name,
                description=product.description,
                price=product.price,
                category=product.category,
            )
            VocabMapper.add_product_id(product.id)
            GraphService.sync_product(
                product_id=product.id,
                name=product.name,
                price=product.price,
                category_id=product.category_id,
                description=product.description,
            )
            results["synced"] += 1
        except Exception:
            results["failed"] += 1

    return {
        "status": "completed",
        "total": len(products),
        **results,
    }


@router.post(
    "/similarity",
    summary="Create Product Similarity",
    description="Create a SIMILAR edge between two products in the knowledge graph.",
)
async def create_similarity(
    data: SimilarityInput,
    token_data: dict = Depends(verify_token),
):
    """
    Create a SIMILAR relationship between two products.

    Used for:
        - Graph-based recommendations (Section 3.5.3)
        - "Sản phẩm tương tự" feature
    """
    success = GraphService.create_similarity(
        product_id_1=data.product_id_1,
        product_id_2=data.product_id_2,
        score=data.score,
    )

    return {
        "status": "created" if success else "failed",
        "product_id_1": data.product_id_1,
        "product_id_2": data.product_id_2,
    }


@router.get(
    "/similar/{product_id}",
    summary="Get Similar Products",
    description="Get products similar to a given product from the knowledge graph.",
)
async def get_similar_products(
    product_id: int,
    limit: int = 5,
    token_data: dict = Depends(verify_token),
):
    """
    Get similar products for a given product ID.

    Queries the Neo4j SIMILAR edges created via /products/similarity.
    Falls back to vector search if graph is not available.
    """
    # Try graph first
    from app.core.database import Neo4jConnection
    from app.models.graph_model import GraphQueries

    session = Neo4jConnection.get_session()
    if session is not None:
        try:
            with session:
                result = session.run(
                    GraphQueries.GET_SIMILAR_PRODUCTS,
                    product_id=product_id,
                    limit=limit,
                )
                products = [
                    SimilarProduct(
                        product_id=record["product_id"],
                        name=record.get("name"),
                        price=record.get("price"),
                    )
                    for record in result
                ]
                if products:
                    return {"product_id": product_id, "similar": products, "source": "graph"}
        except Exception:
            pass

    # Fallback: use vector search with the product's name
    product_data = VectorService._product_data.get(product_id, {})
    query = product_data.get("name", "")
    if query:
        results = VectorService.search(query, top_k=limit + 1)
        similar = [
            SimilarProduct(product_id=pid, name=data.get("name"), price=data.get("price"))
            for pid, score, data in results
            if pid != product_id
        ][:limit]
        return {"product_id": product_id, "similar": similar, "source": "vector"}

    return {"product_id": product_id, "similar": [], "source": "none"}
