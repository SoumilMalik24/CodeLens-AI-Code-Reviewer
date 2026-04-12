from sqlalchemy import Column, String, DateTime, ForeignKey, Text, Float, Integer, Enum, JSON, Boolean
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
import uuid, enum
from core.database import Base

class ReviewStatus(str, enum.Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"

class IssueSeverity(str, enum.Enum):
    CRITICAL = "critical"
    WARNING = "warning"
    INFO = "info"

class IssueCategory(str, enum.Enum):
    BUG = "bug"
    SECURITY = "security"
    PERFORMANCE = "performance"
    BEST_PRACTICE = "best_practice"

class Review(Base):
    __tablename__ = "reviews"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    # FIX: Ensure application logic handles nullable fields properly to avoid unexpected behavior
    code_snippet = Column(Text, nullable=True)
    pr_url = Column(String, nullable=True)
    language = Column(String, nullable=True)
    status = Column(Enum(ReviewStatus), default=ReviewStatus.PENDING)
    bug_score = Column(Float, nullable=True)
    security_score = Column(Float, nullable=True)
    performance_score = Column(Float, nullable=True)
    bestpractice_score = Column(Float, nullable=True)
    overall_score = Column(Float, nullable=True)
    total_tokens_used = Column(Integer, nullable=True)
    total_cost_usd = Column(Float, nullable=True)
    # FIX: Consider indexing the JSON field if it is frequently queried or ensure that the data size is manageable
    langsmith_run_ids = Column(JSON, nullable=True)
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    completed_at = Column(DateTime(timezone=True), nullable=True)

class ReviewFinding(Base):
    __tablename__ = "review_findings"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    review_id = Column(UUID(as_uuid=True), ForeignKey("reviews.id"), nullable=False)
    category = Column(Enum(IssueCategory), nullable=False)
    severity = Column(Enum(IssueSeverity), nullable=False)
    title = Column(String, nullable=False)
    description = Column(Text, nullable=False)
    line_number = Column(Integer, nullable=True)
    fix_suggestion = Column(Text, nullable=True)
    user_feedback = Column(String, nullable=True)
    langsmith_run_id = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())