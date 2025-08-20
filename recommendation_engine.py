"""
Personalized Product Recommendation Engine for Zoorkhan
Implements collaborative filtering and content-based recommendations
"""

from datetime import datetime, timedelta
from sqlalchemy import func, desc, and_
from models import User, Product, Category, Order, OrderItem, CartItem, UserProductView, UserPreference, ProductRecommendation
from app import db
import random
from collections import defaultdict

class RecommendationEngine:
    
    def __init__(self):
        self.weights = {
            'view': 1.0,
            'cart': 2.5,
            'purchase': 5.0,
            'category_preference': 3.0,
            'brand_affinity': 2.0,
            'price_range': 1.5,
            'recency': 2.0
        }
    
    def track_product_view(self, user_id, product_id):
        """Track when a user views a product"""
        if not user_id:
            return
            
        # Update or create product view record
        view_record = UserProductView.query.filter_by(
            user_id=user_id, 
            product_id=product_id
        ).first()
        
        if view_record:
            view_record.view_count += 1
            view_record.last_viewed = datetime.utcnow()
        else:
            view_record = UserProductView(
                user_id=user_id,
                product_id=product_id,
                view_count=1
            )
            db.session.add(view_record)
        
        # Update category preferences
        product = Product.query.get(product_id)
        if product:
            self._update_category_preference(user_id, product.category_id, 'view')
        
        db.session.commit()
    
    def _update_category_preference(self, user_id, category_id, action_type):
        """Update user's preference score for a category based on actions"""
        weight = self.weights.get(action_type, 1.0)
        
        preference = UserPreference.query.filter_by(
            user_id=user_id,
            category_id=category_id
        ).first()
        
        if preference:
            preference.preference_score += weight
            preference.updated_at = datetime.utcnow()
        else:
            preference = UserPreference(
                user_id=user_id,
                category_id=category_id,
                preference_score=weight
            )
            db.session.add(preference)
    
    def get_personalized_recommendations(self, user_id, limit=8, exclude_product_ids=None):
        """Get personalized product recommendations for a user"""
        if exclude_product_ids is None:
            exclude_product_ids = []
            
        # Get cached recommendations first
        cached = self._get_cached_recommendations(user_id, limit, exclude_product_ids)
        if len(cached) >= limit:
            return cached[:limit]
        
        # Generate fresh recommendations
        recommendations = []
        
        # 1. Category-based recommendations (40% weight)
        category_recs = self._get_category_based_recommendations(user_id, exclude_product_ids)
        recommendations.extend([(p, s * 0.4, 'category') for p, s in category_recs[:limit//2]])
        
        # 2. Collaborative filtering recommendations (35% weight)
        collab_recs = self._get_collaborative_recommendations(user_id, exclude_product_ids)
        recommendations.extend([(p, s * 0.35, 'collaborative') for p, s in collab_recs[:limit//3]])
        
        # 3. Trending/Popular products (15% weight)
        trending_recs = self._get_trending_products(exclude_product_ids)
        recommendations.extend([(p, s * 0.15, 'trending') for p, s in trending_recs[:limit//4]])
        
        # 4. Brand affinity recommendations (10% weight)
        brand_recs = self._get_brand_affinity_recommendations(user_id, exclude_product_ids)
        recommendations.extend([(p, s * 0.1, 'brand') for p, s in brand_recs[:limit//4]])
        
        # Remove duplicates and sort by score
        unique_recommendations = {}
        for product, score, rec_type in recommendations:
            if product.id not in unique_recommendations:
                unique_recommendations[product.id] = (product, score, rec_type)
            else:
                # Combine scores for duplicate products
                existing_product, existing_score, existing_type = unique_recommendations[product.id]
                unique_recommendations[product.id] = (product, existing_score + score, f"{existing_type},{rec_type}")
        
        # Sort by score and return top recommendations
        final_recommendations = sorted(
            unique_recommendations.values(), 
            key=lambda x: x[1], 
            reverse=True
        )
        
        # Cache the recommendations
        self._cache_recommendations(user_id, final_recommendations)
        
        return [rec[0] for rec in final_recommendations[:limit]]
    
    def _get_category_based_recommendations(self, user_id, exclude_product_ids):
        """Get recommendations based on user's category preferences"""
        # Get user's top preferred categories
        top_categories = db.session.query(
            UserPreference.category_id,
            UserPreference.preference_score
        ).filter_by(user_id=user_id).order_by(
            desc(UserPreference.preference_score)
        ).limit(3).all()
        
        if not top_categories:
            return []
        
        recommendations = []
        for category_id, pref_score in top_categories:
            # Get top-rated products in this category
            products = Product.query.filter(
                and_(
                    Product.category_id == category_id,
                    Product.is_active == True,
                    ~Product.id.in_(exclude_product_ids)
                )
            ).order_by(desc(Product.stock_quantity)).limit(5).all()
            
            for product in products:
                score = pref_score * random.uniform(0.8, 1.2)  # Add some randomization
                recommendations.append((product, score))
        
        return sorted(recommendations, key=lambda x: x[1], reverse=True)
    
    def _get_collaborative_recommendations(self, user_id, exclude_product_ids):
        """Find similar users and recommend products they liked"""
        # Find users with similar purchase/view patterns
        user_products = set()
        
        # Get products user has interacted with (purchased, viewed, added to cart)
        purchased_products = [p[0] for p in db.session.query(OrderItem.product_id).join(Order).filter(
            Order.user_id == user_id
        ).all()]
        
        viewed_products = [p[0] for p in db.session.query(UserProductView.product_id).filter(
            UserProductView.user_id == user_id
        ).all()]
        
        carted_products = [p[0] for p in db.session.query(CartItem.product_id).filter(
            CartItem.user_id == user_id
        ).all()]
        
        # Combine all interactions
        user_product_ids = set(purchased_products + viewed_products + carted_products)
        
        if not user_product_ids:
            return []
        
        # Find similar users based on overlapping product interactions
        similar_users = defaultdict(int)
        
        # Users who bought similar products
        if user_product_ids:
            similar_user_query = db.session.query(
                Order.user_id,
                func.count(OrderItem.product_id).label('overlap')
            ).join(OrderItem).filter(
                and_(
                    OrderItem.product_id.in_(list(user_product_ids)),
                    Order.user_id != user_id
                )
            ).group_by(Order.user_id).having(
                func.count(OrderItem.product_id) >= 2
            ).order_by(desc('overlap')).limit(10)
        
            for similar_user_id, overlap_count in similar_user_query:
                similar_users[similar_user_id] += overlap_count * 2  # Purchase weight
        
            # Users who viewed similar products
            similar_view_query = db.session.query(
                UserProductView.user_id,
                func.count(UserProductView.product_id).label('overlap')
            ).filter(
                and_(
                    UserProductView.product_id.in_(list(user_product_ids)),
                    UserProductView.user_id != user_id
                )
            ).group_by(UserProductView.user_id).having(
                func.count(UserProductView.product_id) >= 3
            ).order_by(desc('overlap')).limit(10)
        
            for similar_user_id, overlap_count in similar_view_query:
                similar_users[similar_user_id] += overlap_count  # View weight
        
        # Get recommendations from similar users
        recommendations = []
        for similar_user_id, similarity_score in sorted(similar_users.items(), key=lambda x: x[1], reverse=True)[:5]:
            # Get products this similar user liked but current user hasn't interacted with
            similar_user_products = db.session.query(OrderItem.product_id).join(Order).filter(
                and_(
                    Order.user_id == similar_user_id,
                    ~OrderItem.product_id.in_(list(user_product_ids)),
                    ~OrderItem.product_id.in_(exclude_product_ids)
                )
            ).distinct().limit(5).all()
            
            for product_id, in similar_user_products:
                product = Product.query.get(product_id)
                if product and product.is_active:
                    score = similarity_score * random.uniform(0.7, 1.0)
                    recommendations.append((product, score))
        
        return sorted(recommendations, key=lambda x: x[1], reverse=True)
    
    def _get_trending_products(self, exclude_product_ids):
        """Get currently trending/popular products"""
        # Calculate trending score based on recent orders and views
        recent_date = datetime.utcnow() - timedelta(days=30)
        
        trending_query = db.session.query(
            Product,
            (func.coalesce(func.sum(OrderItem.quantity), 0) * 3 + 
             func.coalesce(func.count(UserProductView.id), 0)).label('trend_score')
        ).outerjoin(OrderItem).outerjoin(Order).outerjoin(UserProductView).filter(
            and_(
                Product.is_active == True,
                ~Product.id.in_(exclude_product_ids),
                db.or_(
                    Order.created_at >= recent_date,
                    UserProductView.created_at >= recent_date,
                    Order.created_at.is_(None)  # Include products with no orders
                )
            )
        ).group_by(Product.id).order_by(desc('trend_score')).limit(10)
        
        return [(product, float(score or 0)) for product, score in trending_query]
    
    def _get_brand_affinity_recommendations(self, user_id, exclude_product_ids):
        """Recommend products from brands user has shown interest in"""
        # Get user's brand preferences based on purchases and views
        brand_scores = defaultdict(int)
        
        # Purchased brands
        purchased_brands = db.session.query(
            Product.brand,
            func.count(OrderItem.quantity).label('purchase_count')
        ).join(OrderItem).join(Order).filter(
            Order.user_id == user_id
        ).group_by(Product.brand).all()
        
        for brand, count in purchased_brands:
            if brand:
                brand_scores[brand] += count * 3
        
        # Viewed brands
        viewed_brands = db.session.query(
            Product.brand,
            func.sum(UserProductView.view_count).label('view_count')
        ).join(UserProductView).filter(
            UserProductView.user_id == user_id
        ).group_by(Product.brand).all()
        
        for brand, count in viewed_brands:
            if brand:
                brand_scores[brand] += count or 0
        
        if not brand_scores:
            return []
        
        # Get recommendations from top brands
        recommendations = []
        top_brands = sorted(brand_scores.items(), key=lambda x: x[1], reverse=True)[:3]
        
        for brand, score in top_brands:
            products = Product.query.filter(
                and_(
                    Product.brand == brand,
                    Product.is_active == True,
                    ~Product.id.in_(exclude_product_ids)
                )
            ).order_by(func.random()).limit(3).all()
            
            for product in products:
                rec_score = score * random.uniform(0.6, 1.0)
                recommendations.append((product, rec_score))
        
        return sorted(recommendations, key=lambda x: x[1], reverse=True)
    
    def _get_cached_recommendations(self, user_id, limit, exclude_product_ids):
        """Get cached recommendations if they're recent enough"""
        recent_date = datetime.utcnow() - timedelta(hours=6)  # Cache for 6 hours
        
        cached_recs = db.session.query(ProductRecommendation).join(Product).filter(
            and_(
                ProductRecommendation.user_id == user_id,
                ProductRecommendation.created_at >= recent_date,
                Product.is_active == True,
                ~ProductRecommendation.product_id.in_(exclude_product_ids)
            )
        ).order_by(desc(ProductRecommendation.recommendation_score)).limit(limit).all()
        
        return [rec.product for rec in cached_recs]
    
    def _cache_recommendations(self, user_id, recommendations):
        """Cache recommendations for performance"""
        # Clear old cache
        ProductRecommendation.query.filter_by(user_id=user_id).delete()
        
        # Cache new recommendations
        for i, (product, score, rec_type) in enumerate(recommendations[:20]):  # Cache top 20
            cached_rec = ProductRecommendation(
                user_id=user_id,
                product_id=product.id,
                recommendation_score=score,
                recommendation_type=rec_type
            )
            db.session.add(cached_rec)
        
        db.session.commit()
    
    def get_similar_products(self, product_id, limit=4):
        """Get products similar to a given product"""
        product = Product.query.get(product_id)
        if not product:
            return []
        
        # Find products in same category with similar characteristics
        similar_products = Product.query.filter(
            and_(
                Product.category_id == product.category_id,
                Product.id != product_id,
                Product.is_active == True
            )
        ).order_by(func.random()).limit(limit * 2).all()
        
        # Score based on similarity
        scored_products = []
        for similar_product in similar_products:
            score = 0
            
            # Same brand bonus
            if similar_product.brand == product.brand:
                score += 3
            
            # Similar price range bonus
            price_diff = abs(similar_product.price - product.price) / product.price
            if price_diff < 0.3:  # Within 30% price range
                score += 2
            elif price_diff < 0.5:  # Within 50% price range
                score += 1
            
            # Random factor for diversity
            score += random.uniform(0, 1)
            
            scored_products.append((similar_product, score))
        
        # Return top scored products
        scored_products.sort(key=lambda x: x[1], reverse=True)
        return [product for product, score in scored_products[:limit]]

# Global recommendation engine instance
recommendation_engine = RecommendationEngine()