# backend/models.py
from sqlalchemy import Column, Integer, String, Text, DateTime, Float
from sqlalchemy.types import JSON
from sqlalchemy.sql import func
from .db import Base

class CorridorPlan(Base):
    __tablename__ = "corridor_plans"
    id = Column(Integer, primary_key=True, index=True)
    place = Column(String, index=True)
    network = Column(String, index=True)
    origin = Column(String)
    dest = Column(String)
    k = Column(Integer, default=5)
    diversify = Column(Integer, default=0)
    penalty = Column(Float, default=2.0)
    summary_json = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class SignalAction(Base):
    __tablename__ = "signal_actions"
    id = Column(Integer, primary_key=True, index=True)
    plan_id = Column(Integer, index=True)
    description = Column(String)
    executed_at = Column(DateTime(timezone=True), server_default=func.now())
    status = Column(String, default="logged")

