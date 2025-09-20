"""
Customer Segmentation Interpretations Module

This module provides intelligent interpretations for customer segments based on various
business strategies including income/spending patterns, demographics, behavior, and RFM analysis.
"""

from dataclasses import dataclass
from typing import Dict, List, Any, Optional, Tuple
import pandas as pd
import numpy as np
from sklearn.preprocessing import StandardScaler


@dataclass
class SegmentInterpretation:
    """Represents an interpretation of a customer segment"""
    segment_id: int
    name: str
    description: str
    characteristics: List[str]
    business_strategy: str
    marketing_recommendations: List[str]
    size: int
    percentage: float


@dataclass
class InterpretationResult:
    """Complete interpretation result for all segments"""
    interpretations: List[SegmentInterpretation]
    interpretation_type: str
    summary: str
    key_insights: List[str]


class CustomerSegmentInterpreter:
    """Main class for interpreting customer segments"""
    
    def __init__(self):
        self.interpretation_strategies = {
            'income_spending': self._interpret_income_spending,
            'age_spending': self._interpret_age_spending,
            'behavior': self._interpret_behavior,
            'rfm': self._interpret_rfm,
            'product_preference': self._interpret_product_preference,
            'loyalty': self._interpret_loyalty,
            'geography': self._interpret_geography,
            'auto': self._auto_interpret
        }
    
    def interpret_segments(self, df: pd.DataFrame, labels: np.ndarray, 
                          strategy: str = 'auto') -> InterpretationResult:
        """
        Main method to interpret customer segments
        
        Args:
            df: Original dataframe with customer data
            labels: Cluster labels from segmentation
            strategy: Interpretation strategy to use
            
        Returns:
            InterpretationResult with segment interpretations
        """
        if strategy not in self.interpretation_strategies:
            strategy = 'auto'
        
        # Add cluster labels to dataframe
        df_with_clusters = df.copy()
        df_with_clusters['cluster'] = labels
        
        # Apply interpretation strategy
        return self.interpretation_strategies[strategy](df_with_clusters)
    
    def _auto_interpret(self, df: pd.DataFrame) -> InterpretationResult:
        """Automatically determine the best interpretation strategy based on available columns"""
        columns = [col.lower() for col in df.columns]
        
        # Check for RFM columns
        if any('recency' in col for col in columns) and \
           any('frequency' in col for col in columns) and \
           any('monetary' in col or 'revenue' in col or 'amount' in col for col in columns):
            return self._interpret_rfm(df)
        
        # Check for income and spending columns
        if any('income' in col or 'salary' in col for col in columns) and \
           any('spend' in col or 'amount' in col or 'purchase' in col for col in columns):
            return self._interpret_income_spending(df)
        
        # Check for age and spending columns
        if any('age' in col or 'birth' in col for col in columns) and \
           any('spend' in col or 'amount' in col or 'purchase' in col for col in columns):
            return self._interpret_age_spending(df)
        
        # Default to behavior-based interpretation
        return self._interpret_behavior(df)
    
    def _interpret_income_spending(self, df: pd.DataFrame) -> InterpretationResult:
        """Interpret segments based on income and spending patterns"""
        interpretations = []
        
        # Find income and spending columns
        income_cols = [col for col in df.columns if 'income' in col.lower() or 'salary' in col.lower()]
        spending_cols = [col for col in df.columns if 'spend' in col.lower() or 'amount' in col.lower() or 'purchase' in col.lower()]
        
        if not income_cols or not spending_cols:
            return self._interpret_behavior(df)
        
        income_col = income_cols[0]
        spending_col = spending_cols[0]
        
        # Calculate segment statistics
        segment_stats = df.groupby('cluster').agg({
            income_col: ['mean', 'median'],
            spending_col: ['mean', 'median', 'count']
        }).round(2)
        
        # Determine income and spending levels for each segment
        income_median = df[income_col].median()
        spending_median = df[spending_col].median()
        
        for cluster_id in sorted(df['cluster'].unique()):
            cluster_data = df[df['cluster'] == cluster_id]
            size = len(cluster_data)
            percentage = (size / len(df)) * 100
            
            avg_income = cluster_data[income_col].mean()
            avg_spending = cluster_data[spending_col].mean()
            
            # Categorize income and spending levels
            income_level = 'High' if avg_income > income_median * 1.2 else 'Low' if avg_income < income_median * 0.8 else 'Medium'
            spending_level = 'High' if avg_spending > spending_median * 1.2 else 'Low' if avg_spending < spending_median * 0.8 else 'Medium'
            
            # Generate interpretation based on income-spending combination
            name, description, strategy, recommendations = self._get_income_spending_interpretation(
                income_level, spending_level, avg_income, avg_spending
            )
            
            characteristics = [
                f"Average Income: ${avg_income:,.2f}",
                f"Average Spending: ${avg_spending:,.2f}",
                f"Income Level: {income_level}",
                f"Spending Level: {spending_level}"
            ]
            
            interpretations.append(SegmentInterpretation(
                segment_id=cluster_id,
                name=name,
                description=description,
                characteristics=characteristics,
                business_strategy=strategy,
                marketing_recommendations=recommendations,
                size=size,
                percentage=percentage
            ))
        
        return InterpretationResult(
            interpretations=interpretations,
            interpretation_type="Income & Spending Analysis",
            summary=f"Segmented {len(df)} customers into {len(interpretations)} groups based on income and spending patterns.",
            key_insights=[
                "High-income, high-spending customers represent premium opportunities",
                "High-income, low-spending customers have untapped potential",
                "Low-income, high-spending customers are price-sensitive but engaged"
            ]
        )
    
    def _interpret_age_spending(self, df: pd.DataFrame) -> InterpretationResult:
        """Interpret segments based on age and spending patterns"""
        interpretations = []
        
        # Find age and spending columns
        age_cols = [col for col in df.columns if 'age' in col.lower()]
        spending_cols = [col for col in df.columns if 'spend' in col.lower() or 'amount' in col.lower() or 'purchase' in col.lower()]
        
        if not age_cols or not spending_cols:
            return self._interpret_behavior(df)
        
        age_col = age_cols[0]
        spending_col = spending_cols[0]
        
        spending_median = df[spending_col].median()
        
        for cluster_id in sorted(df['cluster'].unique()):
            cluster_data = df[df['cluster'] == cluster_id]
            size = len(cluster_data)
            percentage = (size / len(df)) * 100
            
            avg_age = cluster_data[age_col].mean()
            avg_spending = cluster_data[spending_col].mean()
            
            # Categorize age groups
            if avg_age < 30:
                age_group = 'Young'
            elif avg_age < 50:
                age_group = 'Middle-aged'
            else:
                age_group = 'Older'
            
            spending_level = 'High' if avg_spending > spending_median else 'Low'
            
            # Generate interpretation
            name, description, strategy, recommendations = self._get_age_spending_interpretation(
                age_group, spending_level, avg_age, avg_spending
            )
            
            characteristics = [
                f"Average Age: {avg_age:.1f} years",
                f"Average Spending: ${avg_spending:,.2f}",
                f"Age Group: {age_group}",
                f"Spending Level: {spending_level}"
            ]
            
            interpretations.append(SegmentInterpretation(
                segment_id=cluster_id,
                name=name,
                description=description,
                characteristics=characteristics,
                business_strategy=strategy,
                marketing_recommendations=recommendations,
                size=size,
                percentage=percentage
            ))
        
        return InterpretationResult(
            interpretations=interpretations,
            interpretation_type="Age & Spending Analysis",
            summary=f"Segmented {len(df)} customers into {len(interpretations)} groups based on age and spending patterns.",
            key_insights=[
                "Young customers with high spending are trend-seekers and early adopters",
                "Middle-aged customers represent stable, family-oriented buyers",
                "Older customers focus on quality and comfort over trends"
            ]
        )
    
    def _interpret_rfm(self, df: pd.DataFrame) -> InterpretationResult:
        """Interpret segments based on RFM (Recency, Frequency, Monetary) analysis"""
        interpretations = []
        
        # Find RFM columns
        recency_cols = [col for col in df.columns if 'recency' in col.lower()]
        frequency_cols = [col for col in df.columns if 'frequency' in col.lower()]
        monetary_cols = [col for col in df.columns if 'monetary' in col.lower() or 'revenue' in col.lower() or 'amount' in col.lower()]
        
        if not (recency_cols and frequency_cols and monetary_cols):
            return self._interpret_behavior(df)
        
        recency_col = recency_cols[0]
        frequency_col = frequency_cols[0]
        monetary_col = monetary_cols[0]
        
        # Calculate medians for comparison
        recency_median = df[recency_col].median()
        frequency_median = df[frequency_col].median()
        monetary_median = df[monetary_col].median()
        
        for cluster_id in sorted(df['cluster'].unique()):
            cluster_data = df[df['cluster'] == cluster_id]
            size = len(cluster_data)
            percentage = (size / len(df)) * 100
            
            avg_recency = cluster_data[recency_col].mean()
            avg_frequency = cluster_data[frequency_col].mean()
            avg_monetary = cluster_data[monetary_col].mean()
            
            # Categorize RFM levels (note: lower recency is better)
            recency_level = 'High' if avg_recency < recency_median * 0.8 else 'Low' if avg_recency > recency_median * 1.2 else 'Medium'
            frequency_level = 'High' if avg_frequency > frequency_median * 1.2 else 'Low' if avg_frequency < frequency_median * 0.8 else 'Medium'
            monetary_level = 'High' if avg_monetary > monetary_median * 1.2 else 'Low' if avg_monetary < monetary_median * 0.8 else 'Medium'
            
            # Generate RFM-based interpretation
            name, description, strategy, recommendations = self._get_rfm_interpretation(
                recency_level, frequency_level, monetary_level
            )
            
            characteristics = [
                f"Average Recency: {avg_recency:.1f} days",
                f"Average Frequency: {avg_frequency:.1f} purchases",
                f"Average Monetary: ${avg_monetary:,.2f}",
                f"RFM Profile: R-{recency_level}, F-{frequency_level}, M-{monetary_level}"
            ]
            
            interpretations.append(SegmentInterpretation(
                segment_id=cluster_id,
                name=name,
                description=description,
                characteristics=characteristics,
                business_strategy=strategy,
                marketing_recommendations=recommendations,
                size=size,
                percentage=percentage
            ))
        
        return InterpretationResult(
            interpretations=interpretations,
            interpretation_type="RFM Analysis",
            summary=f"Segmented {len(df)} customers into {len(interpretations)} groups based on Recency, Frequency, and Monetary value.",
            key_insights=[
                "Champions are your best customers - focus on retention",
                "At-risk customers need immediate attention to prevent churn",
                "New customers have potential - nurture them carefully"
            ]
        )
    
    def _interpret_behavior(self, df: pd.DataFrame) -> InterpretationResult:
        """Generic behavior-based interpretation when specific columns aren't available"""
        interpretations = []
        
        # Use available numeric columns for general behavioral analysis
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        if 'cluster' in numeric_cols:
            numeric_cols.remove('cluster')
        
        for cluster_id in sorted(df['cluster'].unique()):
            cluster_data = df[df['cluster'] == cluster_id]
            size = len(cluster_data)
            percentage = (size / len(df)) * 100
            
            # Calculate cluster characteristics
            characteristics = []
            for col in numeric_cols[:5]:  # Limit to top 5 features
                avg_val = cluster_data[col].mean()
                characteristics.append(f"Average {col}: {avg_val:.2f}")
            
            # Generate generic interpretation
            name = f"Customer Segment {cluster_id + 1}"
            description = f"A distinct customer group representing {percentage:.1f}% of the customer base"
            
            # Basic strategy based on cluster size
            if percentage > 30:
                strategy = "Core customer group - focus on retention and satisfaction"
            elif percentage > 15:
                strategy = "Significant segment - develop targeted campaigns"
            else:
                strategy = "Niche segment - specialized approach needed"
            
            recommendations = [
                "Analyze purchasing patterns for targeted offers",
                "Develop personalized communication strategies",
                "Monitor segment evolution over time"
            ]
            
            interpretations.append(SegmentInterpretation(
                segment_id=cluster_id,
                name=name,
                description=description,
                characteristics=characteristics,
                business_strategy=strategy,
                marketing_recommendations=recommendations,
                size=size,
                percentage=percentage
            ))
        
        return InterpretationResult(
            interpretations=interpretations,
            interpretation_type="Behavioral Analysis",
            summary=f"Segmented {len(df)} customers into {len(interpretations)} behavioral groups.",
            key_insights=[
                "Each segment shows distinct behavioral patterns",
                "Segment sizes indicate market opportunities",
                "Further analysis needed for specific strategies"
            ]
        )
    
    def _interpret_product_preference(self, df: pd.DataFrame) -> InterpretationResult:
        """Interpret segments based on product preferences"""
        interpretations = []
        
        # Find product category columns
        product_cols = [col for col in df.columns if any(keyword in col.lower() for keyword in 
                       ['electronics', 'fashion', 'home', 'grocery', 'tech', 'clothing', 'food'])]
        
        if not product_cols:
            return self._interpret_behavior(df)
        
        for cluster_id in sorted(df['cluster'].unique()):
            cluster_data = df[df['cluster'] == cluster_id]
            size = len(cluster_data)
            percentage = (size / len(df)) * 100
            
            # Calculate average spending per category
            category_spending = {}
            for col in product_cols:
                category_spending[col] = cluster_data[col].mean()
            
            # Find dominant category
            dominant_category = max(category_spending, key=category_spending.get)
            dominant_amount = category_spending[dominant_category]
            
            # Generate interpretation based on dominant category
            name, description, strategy, recommendations = self._get_product_preference_interpretation(
                dominant_category, dominant_amount, category_spending
            )
            
            characteristics = [
                f"Primary Category: {dominant_category.replace('_', ' ').title()}",
                f"Average {dominant_category.replace('_', ' ').title()} Spending: ${dominant_amount:,.2f}"
            ]
            
            # Add top 3 categories
            sorted_categories = sorted(category_spending.items(), key=lambda x: x[1], reverse=True)[:3]
            for cat, amount in sorted_categories[1:]:
                characteristics.append(f"Average {cat.replace('_', ' ').title()} Spending: ${amount:,.2f}")
            
            interpretations.append(SegmentInterpretation(
                segment_id=cluster_id,
                name=name,
                description=description,
                characteristics=characteristics,
                business_strategy=strategy,
                marketing_recommendations=recommendations,
                size=size,
                percentage=percentage
            ))
        
        return InterpretationResult(
            interpretations=interpretations,
            interpretation_type="Product Preference Analysis",
            summary=f"Segmented {len(df)} customers into {len(interpretations)} groups based on product category preferences.",
            key_insights=[
                "Different segments show distinct product preferences",
                "Category-specific marketing can improve conversion rates",
                "Cross-selling opportunities exist between related categories"
            ]
        )
    
    def _interpret_loyalty(self, df: pd.DataFrame) -> InterpretationResult:
        """Interpret segments based on loyalty patterns"""
        interpretations = []
        
        # Find loyalty-related columns
        tenure_cols = [col for col in df.columns if 'tenure' in col.lower() or 'months' in col.lower()]
        satisfaction_cols = [col for col in df.columns if 'satisfaction' in col.lower() or 'rating' in col.lower()]
        loyalty_cols = [col for col in df.columns if 'loyalty' in col.lower() or 'member' in col.lower()]
        frequency_cols = [col for col in df.columns if 'frequency' in col.lower() or 'purchases' in col.lower()]
        
        if not (tenure_cols or satisfaction_cols or loyalty_cols or frequency_cols):
            return self._interpret_behavior(df)
        
        for cluster_id in sorted(df['cluster'].unique()):
            cluster_data = df[df['cluster'] == cluster_id]
            size = len(cluster_data)
            percentage = (size / len(df)) * 100
            
            # Calculate loyalty metrics
            loyalty_metrics = {}
            
            if tenure_cols:
                avg_tenure = cluster_data[tenure_cols[0]].mean()
                loyalty_metrics['tenure'] = avg_tenure
            
            if satisfaction_cols:
                avg_satisfaction = cluster_data[satisfaction_cols[0]].mean()
                loyalty_metrics['satisfaction'] = avg_satisfaction
            
            if loyalty_cols:
                loyalty_rate = cluster_data[loyalty_cols[0]].mean() if cluster_data[loyalty_cols[0]].dtype == 'bool' else cluster_data[loyalty_cols[0]].mean()
                loyalty_metrics['loyalty_rate'] = loyalty_rate
            
            if frequency_cols:
                avg_frequency = cluster_data[frequency_cols[0]].mean()
                loyalty_metrics['frequency'] = avg_frequency
            
            # Generate loyalty-based interpretation
            name, description, strategy, recommendations = self._get_loyalty_interpretation(loyalty_metrics)
            
            characteristics = []
            if 'tenure' in loyalty_metrics:
                characteristics.append(f"Average Tenure: {loyalty_metrics['tenure']:.1f} months")
            if 'satisfaction' in loyalty_metrics:
                characteristics.append(f"Average Satisfaction: {loyalty_metrics['satisfaction']:.1f}/10")
            if 'loyalty_rate' in loyalty_metrics:
                if cluster_data[loyalty_cols[0]].dtype == 'bool':
                    characteristics.append(f"Loyalty Program Members: {loyalty_metrics['loyalty_rate']*100:.1f}%")
                else:
                    characteristics.append(f"Loyalty Score: {loyalty_metrics['loyalty_rate']:.2f}")
            if 'frequency' in loyalty_metrics:
                characteristics.append(f"Average Purchase Frequency: {loyalty_metrics['frequency']:.1f}")
            
            interpretations.append(SegmentInterpretation(
                segment_id=cluster_id,
                name=name,
                description=description,
                characteristics=characteristics,
                business_strategy=strategy,
                marketing_recommendations=recommendations,
                size=size,
                percentage=percentage
            ))
        
        return InterpretationResult(
            interpretations=interpretations,
            interpretation_type="Customer Loyalty Analysis",
            summary=f"Segmented {len(df)} customers into {len(interpretations)} groups based on loyalty patterns.",
            key_insights=[
                "Loyal customers require different retention strategies than new customers",
                "Satisfaction scores correlate with long-term customer value",
                "Loyalty program effectiveness varies by segment"
            ]
        )
    
    def _interpret_geography(self, df: pd.DataFrame) -> InterpretationResult:
        """Interpret segments based on geographic patterns"""
        interpretations = []
        
        # Find geographic columns
        region_cols = [col for col in df.columns if any(keyword in col.lower() for keyword in 
                      ['region', 'area', 'zone', 'location', 'city', 'state', 'country'])]
        
        if not region_cols:
            return self._interpret_behavior(df)
        
        # Use the first geographic column found
        geo_col = region_cols[0]
        
        for cluster_id in sorted(df['cluster'].unique()):
            cluster_data = df[df['cluster'] == cluster_id]
            size = len(cluster_data)
            percentage = (size / len(df)) * 100
            
            # Find dominant geographic region
            region_counts = cluster_data[geo_col].value_counts()
            dominant_region = region_counts.index[0]
            region_percentage = (region_counts.iloc[0] / len(cluster_data)) * 100
            
            # Calculate spending patterns by region
            avg_spending = cluster_data.select_dtypes(include=[np.number]).mean()
            spending_cols = [col for col in avg_spending.index if 'spend' in col.lower() or 'monetary' in col.lower()]
            
            # Generate geographic interpretation
            name, description, strategy, recommendations = self._get_geographic_interpretation(
                dominant_region, region_percentage, avg_spending
            )
            
            characteristics = [
                f"Primary Region: {dominant_region} ({region_percentage:.1f}%)",
                f"Geographic Distribution: {len(region_counts)} regions"
            ]
            
            # Add top regions
            for i, (region, count) in enumerate(region_counts.head(3).items()):
                pct = (count / len(cluster_data)) * 100
                characteristics.append(f"{region}: {pct:.1f}% of segment")
            
            # Add spending info if available
            if spending_cols:
                avg_spend = avg_spending[spending_cols[0]]
                characteristics.append(f"Average Spending: ${avg_spend:,.2f}")
            
            interpretations.append(SegmentInterpretation(
                segment_id=cluster_id,
                name=name,
                description=description,
                characteristics=characteristics,
                business_strategy=strategy,
                marketing_recommendations=recommendations,
                size=size,
                percentage=percentage
            ))
        
        return InterpretationResult(
            interpretations=interpretations,
            interpretation_type="Geographic Analysis",
            summary=f"Segmented {len(df)} customers into {len(interpretations)} groups based on geographic patterns.",
            key_insights=[
                "Geographic segments show distinct spending and preference patterns",
                "Regional marketing strategies can improve local relevance",
                "Distribution and logistics can be optimized by geographic segments"
            ]
        )
    
    def _get_income_spending_interpretation(self, income_level: str, spending_level: str, 
                                          avg_income: float, avg_spending: float) -> Tuple[str, str, str, List[str]]:
        """Get interpretation for income-spending combination"""
        combinations = {
            ('High', 'High'): (
                "Premium VIP Customers",
                "High-value customers with strong purchasing power and high engagement",
                "Focus on premium products, exclusive offers, and exceptional service",
                [
                    "Offer premium product lines and exclusive access",
                    "Provide VIP customer service and personalized experiences",
                    "Implement loyalty programs with high-value rewards",
                    "Focus on retention through exceptional service quality"
                ]
            ),
            ('High', 'Low'): (
                "Untapped Potential",
                "Affluent customers with low spending - significant growth opportunity",
                "Targeted campaigns to increase engagement and spending",
                [
                    "Investigate barriers to spending (awareness, relevance, competition)",
                    "Develop targeted marketing campaigns highlighting value propositions",
                    "Offer trial programs for premium products",
                    "Personalize communications based on interests and preferences"
                ]
            ),
            ('Low', 'High'): (
                "Budget Stretchers",
                "Price-conscious customers who spend significantly relative to their income",
                "Value-focused offerings and discount strategies",
                [
                    "Emphasize value propositions and cost savings",
                    "Offer discount programs and promotional deals",
                    "Develop budget-friendly product lines",
                    "Implement referral programs to leverage their engagement"
                ]
            ),
            ('Low', 'Low'): (
                "Cost-Conscious Minimalists",
                "Budget-constrained customers with minimal spending",
                "Basic service with occasional targeted offers",
                [
                    "Focus on essential products and services",
                    "Offer entry-level pricing and payment plans",
                    "Provide educational content about product value",
                    "Monitor for life stage changes that might increase spending"
                ]
            ),
            ('Medium', 'Medium'): (
                "Steady Regulars",
                "Consistent customers with moderate income and spending patterns",
                "Maintain satisfaction and look for upselling opportunities",
                [
                    "Maintain consistent service quality",
                    "Offer moderate upgrades and cross-selling opportunities",
                    "Implement seasonal promotions",
                    "Focus on long-term relationship building"
                ]
            )
        }
        
        key = (income_level, spending_level)
        if key in combinations:
            return combinations[key]
        else:
            # Default case
            return (
                f"{income_level} Income, {spending_level} Spending",
                f"Customers with {income_level.lower()} income and {spending_level.lower()} spending patterns",
                "Develop targeted strategy based on specific characteristics",
                ["Analyze specific needs and preferences", "Develop customized approach"]
            )
    
    def _get_age_spending_interpretation(self, age_group: str, spending_level: str, 
                                       avg_age: float, avg_spending: float) -> Tuple[str, str, str, List[str]]:
        """Get interpretation for age-spending combination"""
        combinations = {
            ('Young', 'High'): (
                "Trend-Seeking Millennials",
                "Young customers with high disposable income, early adopters of trends",
                "Focus on innovation, social media marketing, and trendy products",
                [
                    "Leverage social media and influencer marketing",
                    "Introduce new and innovative products first to this segment",
                    "Create shareable experiences and social proof",
                    "Offer tech-savvy shopping experiences"
                ]
            ),
            ('Young', 'Low'): (
                "Budget-Conscious Youth",
                "Young customers with limited spending power but high brand awareness",
                "Build brand loyalty through affordable options and engagement",
                [
                    "Offer student discounts and entry-level pricing",
                    "Focus on building long-term brand loyalty",
                    "Provide educational content and value-added services",
                    "Create community and social engagement opportunities"
                ]
            ),
            ('Middle-aged', 'High'): (
                "Family-Focused Buyers",
                "Established customers making family and household purchases",
                "Emphasize quality, reliability, and family value",
                [
                    "Focus on family-oriented products and services",
                    "Emphasize quality, durability, and long-term value",
                    "Offer bulk purchasing and family packages",
                    "Provide excellent customer service and support"
                ]
            ),
            ('Older', 'High'): (
                "Premium Comfort Seekers",
                "Mature customers focused on quality, comfort, and luxury",
                "Premium positioning with emphasis on quality and service",
                [
                    "Emphasize premium quality and craftsmanship",
                    "Provide exceptional customer service and personal attention",
                    "Focus on comfort, convenience, and reliability",
                    "Offer concierge-style services and support"
                ]
            ),
            ('Older', 'Low'): (
                "Price-Sensitive Seniors",
                "Mature customers with fixed incomes and careful spending habits",
                "Value-focused approach with senior-friendly services",
                [
                    "Offer senior discounts and special pricing",
                    "Emphasize value, durability, and practical benefits",
                    "Provide clear, straightforward communication",
                    "Focus on essential products and services"
                ]
            )
        }
        
        key = (age_group, spending_level)
        if key in combinations:
            return combinations[key]
        else:
            return (
                f"{age_group} {spending_level} Spenders",
                f"{age_group} customers with {spending_level.lower()} spending patterns",
                "Develop age-appropriate marketing and product strategies",
                ["Consider life stage needs", "Adapt communication style to age group"]
            )
    
    def _get_rfm_interpretation(self, recency: str, frequency: str, monetary: str) -> Tuple[str, str, str, List[str]]:
        """Get interpretation for RFM combination"""
        # RFM interpretations based on common customer lifecycle patterns
        if recency == 'High' and frequency == 'High' and monetary == 'High':
            return (
                "Champions",
                "Your best customers - recent, frequent, high-value purchasers",
                "Reward and retain these valuable customers",
                [
                    "Offer exclusive products and early access",
                    "Provide VIP customer service",
                    "Ask for referrals and testimonials",
                    "Maintain regular engagement"
                ]
            )
        elif recency == 'High' and frequency == 'High' and monetary in ['Medium', 'Low']:
            return (
                "Loyal Customers",
                "Regular customers with good engagement but moderate spending",
                "Increase spending through upselling and cross-selling",
                [
                    "Offer product upgrades and premium options",
                    "Provide personalized recommendations",
                    "Implement loyalty rewards program",
                    "Focus on increasing average order value"
                ]
            )
        elif recency == 'High' and frequency in ['Medium', 'Low'] and monetary == 'High':
            return (
                "New Customers",
                "Recent high-value customers with potential for growth",
                "Nurture these customers to increase frequency",
                [
                    "Provide excellent onboarding experience",
                    "Send educational content and product guides",
                    "Offer incentives for repeat purchases",
                    "Monitor satisfaction and address concerns quickly"
                ]
            )
        elif recency in ['Medium', 'Low'] and frequency == 'High' and monetary == 'High':
            return (
                "At Risk",
                "Previously valuable customers who haven't purchased recently",
                "Re-engage immediately to prevent churn",
                [
                    "Send personalized win-back campaigns",
                    "Offer special discounts or incentives",
                    "Conduct surveys to understand issues",
                    "Provide customer service outreach"
                ]
            )
        elif recency == 'Low' and frequency == 'Low' and monetary == 'Low':
            return (
                "Hibernating",
                "Long-inactive customers with historically low value",
                "Low-cost re-engagement or consider removal",
                [
                    "Send low-cost email campaigns",
                    "Offer significant discounts to test interest",
                    "Consider removing from active marketing lists",
                    "Focus resources on higher-value segments"
                ]
            )
        else:
            return (
                f"R-{recency}, F-{frequency}, M-{monetary}",
                f"Customers with {recency.lower()} recency, {frequency.lower()} frequency, {monetary.lower()} monetary value",
                "Develop targeted strategy based on RFM profile",
                ["Analyze specific RFM patterns", "Develop customized engagement strategy"]
            )
    
    def _get_product_preference_interpretation(self, dominant_category: str, dominant_amount: float, 
                                             category_spending: Dict[str, float]) -> Tuple[str, str, str, List[str]]:
        """Get interpretation for product preference patterns"""
        category_name = dominant_category.replace('_', ' ').title()
        
        if 'electronics' in dominant_category.lower() or 'tech' in dominant_category.lower():
            return (
                "Tech Enthusiasts",
                f"Customers who prioritize technology and electronics purchases",
                "Focus on latest technology trends and innovation",
                [
                    "Showcase cutting-edge technology and features",
                    "Offer early access to new tech products",
                    "Provide detailed technical specifications",
                    "Create tech-focused content and tutorials"
                ]
            )
        elif 'fashion' in dominant_category.lower() or 'clothing' in dominant_category.lower():
            return (
                "Fashion Lovers",
                f"Style-conscious customers who invest heavily in fashion and accessories",
                "Emphasize trends, style, and personal expression",
                [
                    "Highlight latest fashion trends and seasonal collections",
                    "Offer style consultations and personalized recommendations",
                    "Create lookbooks and style inspiration content",
                    "Implement social sharing and user-generated content campaigns"
                ]
            )
        elif 'home' in dominant_category.lower() or 'household' in dominant_category.lower():
            return (
                "Home & Family Buyers",
                f"Family-oriented customers focused on home improvement and household needs",
                "Emphasize family value, comfort, and home enhancement",
                [
                    "Focus on family-friendly products and bulk options",
                    "Highlight durability and long-term value",
                    "Offer home improvement guides and tips",
                    "Create seasonal home and family campaigns"
                ]
            )
        elif 'grocery' in dominant_category.lower() or 'food' in dominant_category.lower():
            return (
                "Essential Shoppers",
                f"Practical customers focused on everyday necessities and groceries",
                "Emphasize value, convenience, and quality of essentials",
                [
                    "Offer bulk purchasing and subscription services",
                    "Focus on quality and freshness guarantees",
                    "Provide convenient shopping and delivery options",
                    "Highlight health and nutrition benefits"
                ]
            )
        else:
            return (
                f"{category_name} Focused",
                f"Customers with strong preference for {category_name.lower()} products",
                f"Develop specialized {category_name.lower()} strategy",
                [
                    f"Expand {category_name.lower()} product offerings",
                    f"Create {category_name.lower()}-specific promotions",
                    f"Develop expertise in {category_name.lower()} market",
                    f"Build community around {category_name.lower()} interests"
                ]
            )
    
    def _get_loyalty_interpretation(self, loyalty_metrics: Dict[str, float]) -> Tuple[str, str, str, List[str]]:
        """Get interpretation for loyalty patterns"""
        # Determine loyalty level based on available metrics
        loyalty_indicators = []
        
        if 'tenure' in loyalty_metrics:
            if loyalty_metrics['tenure'] > 36:  # 3+ years
                loyalty_indicators.append('long_tenure')
            elif loyalty_metrics['tenure'] < 12:  # Less than 1 year
                loyalty_indicators.append('short_tenure')
        
        if 'satisfaction' in loyalty_metrics:
            if loyalty_metrics['satisfaction'] > 8:
                loyalty_indicators.append('high_satisfaction')
            elif loyalty_metrics['satisfaction'] < 6:
                loyalty_indicators.append('low_satisfaction')
        
        if 'loyalty_rate' in loyalty_metrics:
            if loyalty_metrics['loyalty_rate'] > 0.8:
                loyalty_indicators.append('high_loyalty')
            elif loyalty_metrics['loyalty_rate'] < 0.3:
                loyalty_indicators.append('low_loyalty')
        
        if 'frequency' in loyalty_metrics:
            if loyalty_metrics['frequency'] > 12:  # More than monthly
                loyalty_indicators.append('frequent_buyer')
            elif loyalty_metrics['frequency'] < 4:  # Less than quarterly
                loyalty_indicators.append('infrequent_buyer')
        
        # Generate interpretation based on indicators
        if 'long_tenure' in loyalty_indicators and 'high_satisfaction' in loyalty_indicators:
            return (
                "Brand Loyalists",
                "Long-term, highly satisfied customers who stick with the brand",
                "Maintain satisfaction and leverage for referrals",
                [
                    "Reward loyalty with exclusive benefits",
                    "Ask for testimonials and referrals",
                    "Provide early access to new products",
                    "Maintain consistent quality and service"
                ]
            )
        elif 'short_tenure' in loyalty_indicators and 'high_satisfaction' in loyalty_indicators:
            return (
                "New Loyalists",
                "Recently acquired customers showing high satisfaction and potential",
                "Nurture these customers to build long-term loyalty",
                [
                    "Provide excellent onboarding experience",
                    "Offer loyalty program enrollment incentives",
                    "Send educational content and product guides",
                    "Monitor satisfaction and address issues quickly"
                ]
            )
        elif 'long_tenure' in loyalty_indicators and 'low_satisfaction' in loyalty_indicators:
            return (
                "At-Risk Veterans",
                "Long-term customers with declining satisfaction - high churn risk",
                "Immediate intervention needed to prevent churn",
                [
                    "Conduct satisfaction surveys to identify issues",
                    "Offer personalized solutions and compensation",
                    "Assign dedicated customer success manager",
                    "Implement win-back campaigns with special offers"
                ]
            )
        elif 'frequent_buyer' in loyalty_indicators:
            return (
                "Frequent Shoppers",
                "Highly engaged customers with regular purchase patterns",
                "Maximize value through upselling and cross-selling",
                [
                    "Offer volume discounts and bulk purchasing options",
                    "Provide personalized product recommendations",
                    "Create VIP shopping experiences",
                    "Implement tiered loyalty rewards based on frequency"
                ]
            )
        elif 'infrequent_buyer' in loyalty_indicators:
            return (
                "Occasional Buyers",
                "Customers with sporadic purchase patterns needing re-engagement",
                "Increase purchase frequency through targeted campaigns",
                [
                    "Send re-engagement campaigns with special offers",
                    "Provide reminders about products they've shown interest in",
                    "Offer seasonal promotions and limited-time deals",
                    "Create content to maintain brand awareness"
                ]
            )
        else:
            return (
                "Mixed Loyalty Profile",
                "Customers with varied loyalty indicators requiring balanced approach",
                "Develop multi-faceted loyalty strategy",
                [
                    "Monitor loyalty metrics closely",
                    "Test different engagement strategies",
                    "Personalize communications based on behavior",
                    "Provide flexible loyalty program options"
                ]
            )
    
    def _get_geographic_interpretation(self, dominant_region: str, region_percentage: float, 
                                     avg_spending: pd.Series) -> Tuple[str, str, str, List[str]]:
        """Get interpretation for geographic patterns"""
        region_lower = dominant_region.lower()
        
        if 'urban' in region_lower or any(city in region_lower for city in ['new york', 'los angeles', 'chicago', 'houston']):
            return (
                "Urban Tech-Savvy Buyers",
                f"Metropolitan customers from {dominant_region} with modern shopping preferences",
                "Focus on convenience, technology, and premium experiences",
                [
                    "Emphasize online shopping and mobile experiences",
                    "Offer same-day delivery and pickup options",
                    "Highlight tech-forward and innovative products",
                    "Create urban lifestyle-focused marketing campaigns"
                ]
            )
        elif 'rural' in region_lower or 'country' in region_lower:
            return (
                "Rural Value Seekers",
                f"Rural customers from {dominant_region} focused on practical value",
                "Emphasize value, durability, and essential products",
                [
                    "Focus on practical and durable products",
                    "Offer competitive pricing and value packages",
                    "Provide reliable shipping to rural areas",
                    "Emphasize local community connections"
                ]
            )
        elif 'suburban' in region_lower:
            return (
                "Suburban Family Buyers",
                f"Suburban customers from {dominant_region} with family-oriented needs",
                "Balance convenience with family value propositions",
                [
                    "Focus on family-friendly products and services",
                    "Offer convenient shopping options for busy families",
                    "Provide bulk purchasing and family packages",
                    "Create community-focused marketing initiatives"
                ]
            )
        else:
            return (
                f"{dominant_region} Regional Segment",
                f"Customers primarily from {dominant_region} with regional characteristics",
                "Develop region-specific marketing and product strategies",
                [
                    f"Research specific preferences in {dominant_region}",
                    "Adapt product offerings to regional needs",
                    "Consider local partnerships and distribution",
                    "Customize marketing messages for regional culture"
                ]
            )


def get_segment_interpretations(
    df: pd.DataFrame,
    labels: np.ndarray,
    strategy: str = 'auto',
    column_mapping: Optional[Dict[str, str]] = None,
) -> Dict[str, Any]:
    """
    Main function to get segment interpretations
    
    Args:
        df: Original dataframe with customer data
        labels: Cluster labels from segmentation
        strategy: Interpretation strategy ('auto', 'income_spending', 'age_spending', 'rfm', 'behavior')
        column_mapping: Optional mapping from canonical names -> actual dataset columns.
                        Supported keys: 'income', 'spending', 'age', 'recency', 'frequency', 'monetary'
                        Example: {'income': 'annual_earnings', 'spending': 'avg_monthly_spend'}
    
    Returns:
        Dictionary containing interpretation results
    """
    # If a mapping is provided, create canonical alias columns to make interpretation robust
    if column_mapping:
        df = df.copy()
        for canonical, actual in column_mapping.items():
            if isinstance(canonical, str) and isinstance(actual, str):
                if actual in df.columns:
                    # Create/overwrite a canonical alias column pointing to the actual column
                    df[canonical] = df[actual]
    
    interpreter = CustomerSegmentInterpreter()
    result = interpreter.interpret_segments(df, labels, strategy)
    
    return {
        'interpretations': [
            {
                'segment_id': int(interp.segment_id),
                'name': str(interp.name),
                'description': str(interp.description),
                'characteristics': [str(char) for char in interp.characteristics],
                'business_strategy': str(interp.business_strategy),
                'marketing_recommendations': [str(rec) for rec in interp.marketing_recommendations],
                'size': int(interp.size),
                'percentage': float(interp.percentage)
            }
            for interp in result.interpretations
        ],
        'interpretation_type': str(result.interpretation_type),
        'summary': str(result.summary),
        'key_insights': [str(insight) for insight in result.key_insights]
    }