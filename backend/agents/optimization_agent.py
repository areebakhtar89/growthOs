"""
Optimization Agent for GrowthOS

Handles performance monitoring, A/B testing, and campaign optimization.
"""

from typing import Dict, List, Optional
from dataclasses import dataclass
from datetime import datetime, timedelta


@dataclass
class OptimizationRecommendation:
    """Data structure for optimization recommendations"""
    recommendation_id: str
    category: str
    description: str
    expected_impact: str
    implementation_effort: str
    priority: str
    testable: bool


@dataclass
class ABTest:
    """Data structure for A/B test configuration"""
    test_id: str
    test_name: str
    hypothesis: str
    variants: List[Dict]
    metrics: List[str]
    duration: int
    sample_size: int
    status: str


@dataclass
class OptimizationReport:
    """Data structure for optimization reports"""
    report_id: str
    period: str
    key_findings: List[str]
    recommendations: List[OptimizationRecommendation]
    active_tests: List[ABTest]
    performance_trends: Dict


class OptimizationAgent:
    """
    Optimization Agent responsible for:
    - Performance monitoring and analysis
    - A/B test design and execution
    - Conversion rate optimization
    - Budget optimization
    - Continuous improvement recommendations
    """
    
    def __init__(self, brand_memory=None):
        self.brand_memory = brand_memory
        self.active_tests = {}
        self.performance_history = []
        self.optimization_queue = []
    
    def analyze_performance(self, campaign_data: Dict, time_period: str = "7_days") -> OptimizationReport:
        """Analyze campaign performance and generate optimization recommendations"""
        report_id = f"opt_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        report = OptimizationReport(
            report_id=report_id,
            period=time_period,
            key_findings=self._extract_key_findings(campaign_data),
            recommendations=self._generate_recommendations(campaign_data),
            active_tests=list(self.active_tests.values()),
            performance_trends=self._analyze_performance_trends(campaign_data)
        )
        
        self.performance_history.append(report)
        return report
    
    def design_ab_test(self, hypothesis: str, variants: List[Dict], metrics: List[str]) -> ABTest:
        """Design and setup A/B test"""
        test_id = f"ab_test_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        test = ABTest(
            test_id=test_id,
            test_name=f"Test: {hypothesis}",
            hypothesis=hypothesis,
            variants=variants,
            metrics=metrics,
            duration=self._calculate_test_duration(),
            sample_size=self._calculate_sample_size(),
            status="designing"
        )
        
        self.active_tests[test_id] = test
        return test
    
    def _extract_key_findings(self, campaign_data: Dict) -> List[str]:
        """Extract key performance findings"""
        findings = []
        
        # Analyze conversion rates
        conversion_rate = campaign_data.get("conversion_rate", 0)
        if conversion_rate < 0.02:
            findings.append("Conversion rate below industry average (2%)")
        elif conversion_rate > 0.05:
            findings.append("Conversion rate performing well above average")
        
        # Analyze engagement
        engagement_rate = campaign_data.get("engagement_rate", 0)
        if engagement_rate < 0.03:
            findings.append("Low engagement rate requires content optimization")
        
        # Analyze channel performance
        channels = campaign_data.get("channel_performance", {})
        best_channel = max(channels.items(), key=lambda x: x[1].get("roi", 0)) if channels else None
        if best_channel:
            findings.append(f"{best_channel[0]} channel showing highest ROI")
        
        return findings
    
    def _generate_recommendations(self, campaign_data: Dict) -> List[OptimizationRecommendation]:
        """Generate optimization recommendations"""
        recommendations = []
        
        # Content optimization
        recommendations.append(OptimizationRecommendation(
            recommendation_id="content_opt_1",
            category="content",
            description="Optimize email subject lines to improve open rates",
            expected_impact="15-25% increase in open rates",
            implementation_effort="low",
            priority="high",
            testable=True
        ))
        
        # Channel optimization
        recommendations.append(OptimizationRecommendation(
            recommendation_id="channel_opt_1",
            category="channel",
            description="Reallocate budget to top-performing channels",
            expected_impact="10-20% improvement in overall ROI",
            implementation_effort="medium",
            priority="medium",
            testable=False
        ))
        
        # Timing optimization
        recommendations.append(OptimizationRecommendation(
            recommendation_id="timing_opt_1",
            category="timing",
            description="Test different posting times for social media content",
            expected_impact="5-15% increase in engagement",
            implementation_effort="low",
            priority="low",
            testable=True
        ))
        
        return recommendations
    
    def _analyze_performance_trends(self, campaign_data: Dict) -> Dict:
        """Analyze performance trends over time"""
        return {
            "conversion_trend": "stable",
            "engagement_trend": "increasing",
            "traffic_trend": "decreasing",
            "roi_trend": "improving"
        }
    
    def _calculate_test_duration(self) -> int:
        """Calculate optimal A/B test duration in days"""
        return 14  # 2 weeks typical for statistical significance
    
    def _calculate_sample_size(self) -> int:
        """Calculate required sample size for A/B test"""
        return 1000  # Minimum sample size for statistical significance
    
    def optimize_budget_allocation(self, performance_data: Dict, total_budget: float) -> Dict[str, float]:
        """Optimize budget allocation across channels"""
        channel_performance = performance_data.get("channel_performance", {})
        
        # Calculate ROI-weighted allocation
        total_roi = sum(perf.get("roi", 0) for perf in channel_performance.values())
        
        if total_roi == 0:
            # Equal allocation if no performance data
            channels = list(channel_performance.keys())
            equal_share = total_budget / len(channels) if channels else total_budget
            return {channel: equal_share for channel in channels}
        
        optimized_allocation = {}
        for channel, performance in channel_performance.items():
            roi_weight = performance.get("roi", 0) / total_roi
            optimized_allocation[channel] = total_budget * roi_weight
        
        return optimized_allocation
    
    def predict_performance(self, historical_data: Dict, changes: Dict) -> Dict:
        """Predict performance impact of proposed changes"""
        # Simple prediction model - in reality would use ML
        base_performance = historical_data.get("current_metrics", {})
        
        predicted_impact = {}
        for change_type, change_value in changes.items():
            if change_type == "budget_increase":
                predicted_impact["reach"] = base_performance.get("reach", 0) * (1 + change_value * 0.5)
                predicted_impact["conversions"] = base_performance.get("conversions", 0) * (1 + change_value * 0.3)
            elif change_type == "content_improvement":
                predicted_impact["engagement"] = base_performance.get("engagement", 0) * (1 + change_value * 0.2)
                predicted_impact["conversion_rate"] = base_performance.get("conversion_rate", 0) * (1 + change_value * 0.1)
        
        return predicted_impact
