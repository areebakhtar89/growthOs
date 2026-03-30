"""
Brand Memory System for GrowthOS

Manages persistent storage and retrieval of brand context, campaign history,
performance data, and learned insights across multiple campaigns.
"""

from typing import Dict, List, Optional, Any, Union
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
import json
import uuid


class MemoryType(Enum):
    """Types of memory entries"""
    BRAND_CONTEXT = "brand_context"
    CAMPAIGN_HISTORY = "campaign_history"
    PERFORMANCE_DATA = "performance_data"
    LEARNED_INSIGHTS = "learned_insights"
    COMPETITIVE_ANALYSIS = "competitive_analysis"
    AUDIENCE_INSIGHTS = "audience_insights"
    CONTENT_PERFORMANCE = "content_performance"
    CHANNEL_OPTIMIZATION = "channel_optimization"


@dataclass
class MemoryEntry:
    """Individual memory entry"""
    entry_id: str
    memory_type: MemoryType
    content: Dict[str, Any]
    campaign_id: Optional[str] = None
    tags: List[str] = field(default_factory=list)
    importance_score: float = 1.0
    created_at: datetime = field(default_factory=datetime.now)
    last_accessed: datetime = field(default_factory=datetime.now)
    access_count: int = 0
    expiration_date: Optional[datetime] = None
    
    def __post_init__(self):
        if not self.entry_id:
            self.entry_id = f"memory_{uuid.uuid4().hex[:12]}"


class BrandMemory:
    """
    Brand Memory System for persistent knowledge storage
    
    Provides:
    - Long-term storage of brand context and preferences
    - Campaign history and performance tracking
    - Learned insights and optimization patterns
    - Competitive intelligence and audience insights
    - Content and channel performance memory
    """
    
    def __init__(self):
        self.memory_entries: Dict[str, MemoryEntry] = {}
        self.brand_profiles: Dict[str, Dict[str, Any]] = {}
        self.campaign_memories: Dict[str, List[str]] = {}  # campaign_id -> memory_entry_ids
        self.insight_patterns: Dict[str, List[Dict[str, Any]]] = {}
    
    def store_brand_context(self, brand_id: str, context: Dict[str, Any]) -> str:
        """Store brand context information"""
        entry = MemoryEntry(
            entry_id="",
            memory_type=MemoryType.BRAND_CONTEXT,
            content=context,
            tags=["brand", "context"],
            importance_score=10.0  # High importance for brand context
        )
        
        self.memory_entries[entry.entry_id] = entry
        self.brand_profiles[brand_id] = context
        
        return entry.entry_id
    
    def store_campaign_memory(self, campaign_id: str, memory_type: MemoryType, 
                            content: Dict[str, Any], tags: List[str] = None,
                            importance_score: float = 1.0) -> str:
        """Store campaign-related memory"""
        entry = MemoryEntry(
            entry_id="",
            memory_type=memory_type,
            content=content,
            campaign_id=campaign_id,
            tags=tags or [],
            importance_score=importance_score
        )
        
        self.memory_entries[entry.entry_id] = entry
        
        # Link to campaign
        if campaign_id not in self.campaign_memories:
            self.campaign_memories[campaign_id] = []
        self.campaign_memories[campaign_id].append(entry.entry_id)
        
        return entry.entry_id
    
    def store_performance_data(self, campaign_id: str, metrics: Dict[str, Any],
                            channel: Optional[str] = None) -> str:
        """Store campaign performance data"""
        tags = ["performance", "metrics"]
        if channel:
            tags.append(f"channel_{channel}")
        
        content = {
            "metrics": metrics,
            "channel": channel,
            "recorded_at": datetime.now().isoformat()
        }
        
        return self.store_campaign_memory(
            campaign_id,
            MemoryType.PERFORMANCE_DATA,
            content,
            tags,
            importance_score=5.0
        )
    
    def store_learned_insight(self, insight_type: str, insight: Dict[str, Any],
                           confidence: float = 0.8, campaign_ids: List[str] = None) -> str:
        """Store learned insights from campaign analysis"""
        content = {
            "insight_type": insight_type,
            "insight": insight,
            "confidence": confidence,
            "supporting_campaigns": campaign_ids or [],
            "discovered_at": datetime.now().isoformat()
        }
        
        entry = MemoryEntry(
            entry_id="",
            memory_type=MemoryType.LEARNED_INSIGHTS,
            content=content,
            tags=["insight", insight_type, "learned"],
            importance_score=confidence * 10
        )
        
        self.memory_entries[entry.entry_id] = entry
        
        # Store in insight patterns for quick access
        if insight_type not in self.insight_patterns:
            self.insight_patterns[insight_type] = []
        self.insight_patterns[insight_type].append(content)
        
        return entry.entry_id
    
    def retrieve_brand_context(self, brand_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve brand context for a brand"""
        return self.brand_profiles.get(brand_id)
    
    def retrieve_campaign_memories(self, campaign_id: str, 
                                 memory_types: List[MemoryType] = None) -> List[MemoryEntry]:
        """Retrieve all memories for a specific campaign"""
        campaign_memory_ids = self.campaign_memories.get(campaign_id, [])
        memories = []
        
        for memory_id in campaign_memory_ids:
            if memory_id in self.memory_entries:
                entry = self.memory_entries[memory_id]
                if not memory_types or entry.memory_type in memory_types:
                    # Update access statistics
                    entry.last_accessed = datetime.now()
                    entry.access_count += 1
                    memories.append(entry)
        
        return memories
    
    def retrieve_similar_campaigns(self, current_context: Dict[str, Any],
                                 limit: int = 5) -> List[Dict[str, Any]]:
        """Retrieve similar campaigns based on context"""
        similar_campaigns = []
        
        # Simple similarity matching based on industry and objectives
        current_industry = current_context.get("industry", "").lower()
        current_objectives = current_context.get("objectives", [])
        
        for campaign_id, memory_ids in self.campaign_memories.items():
            campaign_context = None
            
            # Find brand context for this campaign
            for memory_id in memory_ids:
                if memory_id in self.memory_entries:
                    entry = self.memory_entries[memory_id]
                    if entry.memory_type == MemoryType.BRAND_CONTEXT:
                        campaign_context = entry.content
                        break
            
            if campaign_context:
                # Calculate similarity score
                similarity_score = 0.0
                
                # Industry match
                if campaign_context.get("industry", "").lower() == current_industry:
                    similarity_score += 0.5
                
                # Objectives overlap
                campaign_objectives = campaign_context.get("objectives", [])
                objective_overlap = len(set(current_objectives) & set(campaign_objectives))
                if campaign_objectives:
                    similarity_score += (objective_overlap / len(campaign_objectives)) * 0.5
                
                if similarity_score > 0.3:  # Threshold for similarity
                    similar_campaigns.append({
                        "campaign_id": campaign_id,
                        "context": campaign_context,
                        "similarity_score": similarity_score
                    })
        
        # Sort by similarity and return top results
        similar_campaigns.sort(key=lambda x: x["similarity_score"], reverse=True)
        return similar_campaigns[:limit]
    
    def retrieve_performance_patterns(self, metric_type: str, 
                                   industry: Optional[str] = None) -> List[Dict[str, Any]]:
        """Retrieve performance patterns for specific metrics"""
        patterns = []
        
        for entry in self.memory_entries.values():
            if entry.memory_type == MemoryType.PERFORMANCE_DATA:
                content = entry.content
                metrics = content.get("metrics", {})
                
                if metric_type in metrics:
                    pattern_data = {
                        "campaign_id": entry.campaign_id,
                        "metric_value": metrics[metric_type],
                        "channel": content.get("channel"),
                        "recorded_at": content.get("recorded_at"),
                        "importance": entry.importance_score
                    }
                    
                    # Filter by industry if specified
                    if industry:
                        # Would need to link to campaign context for industry
                        pass
                    
                    patterns.append(pattern_data)
        
        return patterns
    
    def retrieve_insights(self, insight_type: Optional[str] = None,
                         min_confidence: float = 0.5) -> List[Dict[str, Any]]:
        """Retrieve learned insights, optionally filtered by type and confidence"""
        insights = []
        
        for entry in self.memory_entries.values():
            if entry.memory_type == MemoryType.LEARNED_INSIGHTS:
                content = entry.content
                
                if (not insight_type or content.get("insight_type") == insight_type) and \
                   content.get("confidence", 0) >= min_confidence:
                    insights.append(content)
                    # Update access
                    entry.last_accessed = datetime.now()
                    entry.access_count += 1
        
        # Sort by confidence and importance
        insights.sort(key=lambda x: (x.get("confidence", 0), x.get("importance", 0)), reverse=True)
        return insights
    
    def get_channel_performance_history(self, channel: str, 
                                       limit: int = 50) -> List[Dict[str, Any]]:
        """Get historical performance data for a specific channel"""
        channel_data = []
        
        for entry in self.memory_entries.values():
            if entry.memory_type == MemoryType.CHANNEL_OPTIMIZATION:
                content = entry.content
                if content.get("channel") == channel:
                    channel_data.append(content)
        
        # Sort by date and limit results
        channel_data.sort(key=lambda x: x.get("date", ""), reverse=True)
        return channel_data[:limit]
    
    def analyze_content_performance(self, content_type: str) -> Dict[str, Any]:
        """Analyze performance of specific content types"""
        content_entries = []
        
        for entry in self.memory_entries.values():
            if entry.memory_type == MemoryType.CONTENT_PERFORMANCE:
                content = entry.content
                if content.get("content_type") == content_type:
                    content_entries.append(content)
        
        if not content_entries:
            return {"message": "No data found for this content type"}
        
        # Calculate aggregate metrics
        total_engagement = sum(entry.get("engagement", 0) for entry in content_entries)
        total_conversions = sum(entry.get("conversions", 0) for entry in content_entries)
        avg_engagement_rate = total_engagement / len(content_entries) if content_entries else 0
        avg_conversion_rate = total_conversions / len(content_entries) if content_entries else 0
        
        return {
            "content_type": content_type,
            "sample_size": len(content_entries),
            "avg_engagement_rate": avg_engagement_rate,
            "avg_conversion_rate": avg_conversion_rate,
            "top_performers": sorted(content_entries, 
                                    key=lambda x: x.get("engagement", 0), 
                                    reverse=True)[:5]
        }
    
    def cleanup_expired_memories(self) -> int:
        """Remove expired memory entries"""
        current_time = datetime.now()
        expired_count = 0
        
        expired_ids = [
            entry_id for entry_id, entry in self.memory_entries.items()
            if entry.expiration_date and entry.expiration_date < current_time
        ]
        
        for entry_id in expired_ids:
            del self.memory_entries[entry_id]
            expired_count += 1
        
        return expired_count
    
    def get_memory_statistics(self) -> Dict[str, Any]:
        """Get statistics about memory usage"""
        total_entries = len(self.memory_entries)
        entries_by_type = {}
        total_access_count = 0
        
        for entry in self.memory_entries.values():
            entries_by_type[entry.memory_type.value] = entries_by_type.get(entry.memory_type.value, 0) + 1
            total_access_count += entry.access_count
        
        return {
            "total_entries": total_entries,
            "entries_by_type": entries_by_type,
            "total_access_count": total_access_count,
            "brand_profiles": len(self.brand_profiles),
            "campaign_memories": len(self.campaign_memories),
            "insight_patterns": len(self.insight_patterns),
            "avg_importance_score": sum(e.importance_score for e in self.memory_entries.values()) / total_entries if total_entries > 0 else 0
        }
    
    def export_memory_data(self, format: str = "json") -> str:
        """Export memory data for backup or analysis"""
        export_data = {
            "export_timestamp": datetime.now().isoformat(),
            "memory_entries": {
                entry_id: {
                    "memory_type": entry.memory_type.value,
                    "content": entry.content,
                    "campaign_id": entry.campaign_id,
                    "tags": entry.tags,
                    "importance_score": entry.importance_score,
                    "created_at": entry.created_at.isoformat(),
                    "access_count": entry.access_count
                }
                for entry_id, entry in self.memory_entries.items()
            },
            "brand_profiles": self.brand_profiles,
            "campaign_memories": self.campaign_memories,
            "insight_patterns": self.insight_patterns
        }
        
        if format.lower() == "json":
            return json.dumps(export_data, indent=2, default=str)
        else:
            raise ValueError(f"Unsupported export format: {format}")
    
    def import_memory_data(self, data: str, format: str = "json") -> int:
        """Import memory data from backup"""
        if format.lower() == "json":
            import_data = json.loads(data)
        else:
            raise ValueError(f"Unsupported import format: {format}")
        
        imported_count = 0
        
        # Import memory entries
        for entry_id, entry_data in import_data.get("memory_entries", {}).items():
            entry = MemoryEntry(
                entry_id=entry_id,
                memory_type=MemoryType(entry_data["memory_type"]),
                content=entry_data["content"],
                campaign_id=entry_data.get("campaign_id"),
                tags=entry_data.get("tags", []),
                importance_score=entry_data.get("importance_score", 1.0),
                created_at=datetime.fromisoformat(entry_data["created_at"]),
                access_count=entry_data.get("access_count", 0)
            )
            self.memory_entries[entry_id] = entry
            imported_count += 1
        
        # Import other data structures
        self.brand_profiles.update(import_data.get("brand_profiles", {}))
        self.campaign_memories.update(import_data.get("campaign_memories", {}))
        self.insight_patterns.update(import_data.get("insight_patterns", {}))
        
        return imported_count
