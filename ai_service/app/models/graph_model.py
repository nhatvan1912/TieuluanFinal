"""
Knowledge Graph model - Neo4j Cypher queries.
Implements Section 3.5 - Graph-based recommendations.

Nodes: User, Product
Edges: BUY, VIEW, SIMILAR
"""


class GraphQueries:
    """
    Cypher query templates for Neo4j Knowledge Graph.
    Maps to Section 3.5.2 and 3.5.3.
    """

    # ── Node Creation ──

    CREATE_USER = """
    MERGE (u:User {id: $user_id})
    RETURN u
    """

    CREATE_PRODUCT = """
    MERGE (p:Product {id: $product_id})
    SET p.name = $name,
        p.price = $price,
        p.category_id = $category_id,
        p.description = $description
    RETURN p
    """

    # ── Edge Creation (Section 3.5.2) ──

    CREATE_VIEW_RELATION = """
    MATCH (u:User {id: $user_id})
    MATCH (p:Product {id: $product_id})
    MERGE (u)-[r:VIEW]->(p)
    SET r.count = COALESCE(r.count, 0) + 1,
        r.last_at = datetime()
    RETURN r
    """

    CREATE_BUY_RELATION = """
    MATCH (u:User {id: $user_id})
    MATCH (p:Product {id: $product_id})
    MERGE (u)-[r:BUY]->(p)
    SET r.count = COALESCE(r.count, 0) + 1,
        r.last_at = datetime()
    RETURN r
    """

    CREATE_CART_RELATION = """
    MATCH (u:User {id: $user_id})
    MATCH (p:Product {id: $product_id})
    MERGE (u)-[r:ADD_TO_CART]->(p)
    SET r.count = COALESCE(r.count, 0) + 1,
        r.last_at = datetime()
    RETURN r
    """

    CREATE_SIMILAR_RELATION = """
    MATCH (p1:Product {id: $product_id_1})
    MATCH (p2:Product {id: $product_id_2})
    MERGE (p1)-[r:SIMILAR]->(p2)
    SET r.score = $score
    RETURN r
    """

    # ── Recommendation Queries (Section 3.5.3) ──

    # "Users who bought X also bought Y"
    RECOMMEND_BY_PURCHASE = """
    MATCH (u:User {id: $user_id})-[:BUY]->(p:Product)-[:SIMILAR]->(rec:Product)
    WHERE NOT (u)-[:BUY]->(rec)
    RETURN DISTINCT rec.id AS product_id, 
           COUNT(*) AS score
    ORDER BY score DESC
    LIMIT $limit
    """

    # Collaborative filtering: users with similar behavior
    RECOMMEND_COLLABORATIVE = """
    MATCH (u:User {id: $user_id})-[:BUY]->(p:Product)<-[:BUY]-(other:User)
    MATCH (other)-[:BUY]->(rec:Product)
    WHERE NOT (u)-[:BUY]->(rec)
    RETURN DISTINCT rec.id AS product_id,
           COUNT(DISTINCT other) AS score
    ORDER BY score DESC
    LIMIT $limit
    """

    # Content-based: similar products by category
    RECOMMEND_BY_CATEGORY = """
    MATCH (u:User {id: $user_id})-[:VIEW|BUY]->(p:Product)
    MATCH (rec:Product)
    WHERE rec.category_id = p.category_id
      AND rec.id <> p.id
      AND NOT (u)-[:BUY]->(rec)
    RETURN DISTINCT rec.id AS product_id,
           COUNT(*) AS score
    ORDER BY score DESC
    LIMIT $limit
    """

    # Get similar products for a specific product
    GET_SIMILAR_PRODUCTS = """
    MATCH (p:Product {id: $product_id})-[:SIMILAR]->(rec:Product)
    RETURN rec.id AS product_id, rec.name AS name, rec.price AS price
    ORDER BY rec.price ASC
    LIMIT $limit
    """
