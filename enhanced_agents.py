"""
Enhanced AI Agent System with Self-Evolving Strategies
====================================================

Advanced multi-agent system with genetic algorithm-powered strategy evolution,
hardware-aware optimization, and multi-modal market intelligence.
"""

import asyncio
import json
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Tuple, Union
from dataclasses import dataclass, field
from abc import ABC, abstractmethod
import random
import hashlib
from enum import Enum
import threading
import time

# Import our modules
from hardware_detector import hardware_detector
from config_manager import config_manager

class StrategyType(Enum):
    """Strategy type enumeration"""
    TREND_FOLLOWING = "trend_following"
    MEAN_REVERSION = "mean_reversion"
    MOMENTUM = "momentum"
    BREAKOUT = "breakout"
    ARBITRAGE = "arbitrage"
    MARKET_MAKING = "market_making"
    ML_PREDICTION = "ml_prediction"
    HYBRID = "hybrid"

class SignalType(Enum):
    """Signal type enumeration"""
    BUY = "buy"
    SELL = "sell"
    HOLD = "hold"
    STRONG_BUY = "strong_buy"
    STRONG_SELL = "strong_sell"

@dataclass
class MarketData:
    """Market data structure"""
    symbol: str
    timestamp: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float
    quote_volume: float
    trades: int
    bid: float
    ask: float
    spread: float
    
    # Technical indicators
    sma_20: float = 0.0
    sma_50: float = 0.0
    ema_12: float = 0.0
    ema_26: float = 0.0
    rsi: float = 0.0
    macd: float = 0.0
    macd_signal: float = 0.0
    bollinger_upper: float = 0.0
    bollinger_lower: float = 0.0
    bollinger_middle: float = 0.0
    atr: float = 0.0
    stochastic_k: float = 0.0
    stochastic_d: float = 0.0
    
    # Market microstructure
    order_book_imbalance: float = 0.0
    bid_ask_pressure: float = 0.0
    volume_profile: Dict[str, float] = field(default_factory=dict)
    
    # Alternative data
    sentiment_score: float = 0.0
    news_sentiment: float = 0.0
    social_sentiment: float = 0.0
    on_chain_metrics: Dict[str, float] = field(default_factory=dict)

@dataclass
class TradingSignal:
    """Trading signal structure"""
    symbol: str
    signal_type: SignalType
    confidence: float  # 0.0 to 1.0
    strategy_id: str
    agent_id: str
    timestamp: datetime
    entry_price: float
    stop_loss: float
    take_profit: float
    position_size: float
    reasoning: List[str]
    metadata: Dict[str, Any] = field(default_factory=dict)

@dataclass
class StrategyPerformance:
    """Strategy performance metrics"""
    strategy_id: str
    total_trades: int
    winning_trades: int
    losing_trades: int
    win_rate: float
    total_return: float
    average_return: float
    max_drawdown: float
    sharpe_ratio: float
    profit_factor: float
    average_holding_period: timedelta
    volatility: float
    last_updated: datetime

class BaseEnhancedAgent(ABC):
    """Base class for enhanced AI agents"""
    
    def __init__(self, agent_id: str, model_config: Dict[str, Any]):
        self.agent_id = agent_id
        self.model_config = model_config
        self.memory = []
        self.learning_rate = 0.01
        self.performance_history = []
        self.confidence_threshold = 0.6
        self.last_analysis = None
        self.is_initialized = False
        
        # Hardware-aware settings
        self.hardware_profile = hardware_detector.profile
        self.optimal_batch_size = self.hardware_profile.optimal_batch_size
        self.use_gpu = self.hardware_profile.gpu_available
        
    @abstractmethod
    async def analyze(self, market_data: MarketData, context: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze market data and return insights"""
        pass
    
    @abstractmethod
    async def generate_signal(self, analysis: Dict[str, Any]) -> Optional[TradingSignal]:
        """Generate trading signal based on analysis"""
        pass
    
    def update_performance(self, signal: TradingSignal, outcome: Dict[str, Any]) -> None:
        """Update agent performance based on signal outcome"""
        self.performance_history.append({
            'signal': signal,
            'outcome': outcome,
            'timestamp': datetime.now()
        })
        
        # Update learning rate based on performance
        if outcome.get('success', False):
            self.learning_rate *= 1.01
        else:
            self.learning_rate *= 0.99
        
        # Limit learning rate
        self.learning_rate = max(0.001, min(0.1, self.learning_rate))
    
    def get_performance_metrics(self) -> Dict[str, Any]:
        """Get agent performance metrics"""
        if not self.performance_history:
            return {
                'accuracy': 0.0,
                'total_signals': 0,
                'avg_confidence': 0.0,
                'learning_rate': self.learning_rate
            }
        
        total_signals = len(self.performance_history)
        successful_signals = sum(1 for outcome in self.performance_history 
                               if outcome['outcome'].get('success', False))
        avg_confidence = np.mean([signal['signal'].confidence for signal in self.performance_history])
        
        return {
            'accuracy': successful_signals / total_signals if total_signals > 0 else 0.0,
            'total_signals': total_signals,
            'avg_confidence': avg_confidence,
            'learning_rate': self.learning_rate
        }

class SentimentAnalysisAgent(BaseEnhancedAgent):
    """Advanced sentiment analysis agent"""
    
    def __init__(self, agent_id: str = "sentiment_agent"):
        super().__init__(agent_id, {
            'model_name': 'sentiment-analyzer',
            'max_tokens': 1024,
            'temperature': 0.3
        })
        self.sentiment_sources = ['news', 'social', 'on_chain', 'technical']
        self.sentiment_weights = {
            'news': 0.3,
            'social': 0.2,
            'on_chain': 0.2,
            'technical': 0.3
        }
        
    async def analyze(self, market_data: MarketData, context: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze market sentiment from multiple sources"""
        
        # News sentiment analysis
        news_sentiment = self._analyze_news_sentiment(market_data, context)
        
        # Social media sentiment
        social_sentiment = self._analyze_social_sentiment(market_data, context)
        
        # On-chain sentiment
        on_chain_sentiment = self._analyze_on_chain_sentiment(market_data, context)
        
        # Technical sentiment (market structure)
        technical_sentiment = self._analyze_technical_sentiment(market_data, context)
        
        # Combine sentiments with weights
        combined_sentiment = (
            news_sentiment * self.sentiment_weights['news'] +
            social_sentiment * self.sentiment_weights['social'] +
            on_chain_sentiment * self.sentiment_weights['on_chain'] +
            technical_sentiment * self.sentiment_weights['technical']
        )
        
        analysis = {
            'sentiment_score': combined_sentiment,
            'sentiment_breakdown': {
                'news': news_sentiment,
                'social': social_sentiment,
                'on_chain': on_chain_sentiment,
                'technical': technical_sentiment
            },
            'confidence': self._calculate_sentiment_confidence(market_data),
            'reasoning': self._generate_sentiment_reasoning(combined_sentiment),
            'timestamp': datetime.now()
        }
        
        self.last_analysis = analysis
        return analysis
    
    def _analyze_news_sentiment(self, market_data: MarketData, context: Dict[str, Any]) -> float:
        """Analyze news sentiment"""
        # Mock implementation - in production, this would use news APIs
        base_sentiment = market_data.news_sentiment
        
        # Adjust based on recent price action
        price_change = (market_data.close - market_data.open) / market_data.open
        if price_change > 0.05:
            base_sentiment += 0.2
        elif price_change < -0.05:
            base_sentiment -= 0.2
        
        return max(-1.0, min(1.0, base_sentiment))
    
    def _analyze_social_sentiment(self, market_data: MarketData, context: Dict[str, Any]) -> float:
        """Analyze social media sentiment"""
        # Mock implementation
        return market_data.social_sentiment
    
    def _analyze_on_chain_sentiment(self, market_data: MarketData, context: Dict[str, Any]) -> float:
        """Analyze on-chain sentiment"""
        # Mock implementation
        whale_activity = market_data.on_chain_metrics.get('whale_transactions', 0)
        if whale_activity > 10:
            return 0.3
        elif whale_activity < -10:
            return -0.3
        return 0.0
    
    def _analyze_technical_sentiment(self, market_data: MarketData, context: Dict[str, Any]) -> float:
        """Analyze technical sentiment"""
        sentiment = 0.0
        
        # RSI sentiment
        if market_data.rsi > 70:
            sentiment -= 0.3  # Overbought
        elif market_data.rsi < 30:
            sentiment += 0.3  # Oversold
        
        # MACD sentiment
        if market_data.macd > market_data.macd_signal:
            sentiment += 0.2
        else:
            sentiment -= 0.2
        
        # Bollinger Bands sentiment
        if market_data.close > market_data.bollinger_upper:
            sentiment -= 0.2
        elif market_data.close < market_data.bollinger_lower:
            sentiment += 0.2
        
        return max(-1.0, min(1.0, sentiment))
    
    def _calculate_sentiment_confidence(self, market_data: MarketData) -> float:
        """Calculate confidence in sentiment analysis"""
        # Base confidence
        confidence = 0.7
        
        # Adjust based on data availability
        if market_data.volume > market_data.volume * 1.5:  # High volume
            confidence += 0.1
        
        if abs(market_data.sentiment_score) > 0.5:  # Strong sentiment
            confidence += 0.1
        
        return min(1.0, confidence)
    
    def _generate_sentiment_reasoning(self, sentiment_score: float) -> List[str]:
        """Generate reasoning for sentiment analysis"""
        reasoning = []
        
        if sentiment_score > 0.5:
            reasoning.append("Strong positive sentiment across multiple sources")
        elif sentiment_score > 0.2:
            reasoning.append("Moderate positive sentiment detected")
        elif sentiment_score < -0.5:
            reasoning.append("Strong negative sentiment across multiple sources")
        elif sentiment_score < -0.2:
            reasoning.append("Moderate negative sentiment detected")
        else:
            reasoning.append("Neutral sentiment with mixed signals")
        
        return reasoning
    
    async def generate_signal(self, analysis: Dict[str, Any]) -> Optional[TradingSignal]:
        """Generate trading signal based on sentiment analysis"""
        sentiment_score = analysis['sentiment_score']
        confidence = analysis['confidence']
        
        if confidence < self.confidence_threshold:
            return None
        
        # Determine signal type based on sentiment
        if sentiment_score > 0.3:
            signal_type = SignalType.BUY
        elif sentiment_score < -0.3:
            signal_type = SignalType.SELL
        else:
            return None
        
        # Generate signal
        signal = TradingSignal(
            symbol="",  # Will be filled by orchestrator
            signal_type=signal_type,
            confidence=confidence,
            strategy_id=f"sentiment_{self.agent_id}",
            agent_id=self.agent_id,
            timestamp=datetime.now(),
            entry_price=0.0,  # Will be filled by orchestrator
            stop_loss=0.0,    # Will be calculated
            take_profit=0.0,  # Will be calculated
            position_size=0.0, # Will be calculated
            reasoning=analysis['reasoning']
        )
        
        return signal

class TechnicalAnalysisAgent(BaseEnhancedAgent):
    """Advanced technical analysis agent"""
    
    def __init__(self, agent_id: str = "technical_agent"):
        super().__init__(agent_id, {
            'model_name': 'technical-analyzer',
            'max_tokens': 2048,
            'temperature': 0.2
        })
        self.indicators = ['rsi', 'macd', 'bollinger_bands', 'stochastic', 'atr']
        self.timeframes = ['1m', '5m', '15m', '1h', '4h', '1d']
        
    async def analyze(self, market_data: MarketData, context: Dict[str, Any]) -> Dict[str, Any]:
        """Perform comprehensive technical analysis"""
        
        # Multi-timeframe analysis
        timeframe_analysis = {}
        
        for timeframe in self.timeframes:
            tf_data = self._get_timeframe_data(market_data, timeframe)
            timeframe_analysis[timeframe] = self._analyze_timeframe(tf_data)
        
        # Combine timeframe analyses
        combined_analysis = self._combine_timeframe_analyses(timeframe_analysis)
        
        # Pattern recognition
        patterns = self._recognize_patterns(market_data)
        
        # Support and resistance levels
        support_resistance = self._calculate_support_resistance(market_data)
        
        analysis = {
            'timeframe_analysis': timeframe_analysis,
            'combined_analysis': combined_analysis,
            'patterns': patterns,
            'support_resistance': support_resistance,
            'confidence': self._calculate_technical_confidence(market_data, combined_analysis),
            'reasoning': self._generate_technical_reasoning(combined_analysis, patterns),
            'timestamp': datetime.now()
        }
        
        self.last_analysis = analysis
        return analysis
    
    def _get_timeframe_data(self, market_data: MarketData, timeframe: str) -> MarketData:
        """Get data for specific timeframe (mock implementation)"""
        return market_data
    
    def _analyze_timeframe(self, market_data: MarketData) -> Dict[str, Any]:
        """Analyze single timeframe"""
        analysis = {}
        
        # RSI analysis
        if market_data.rsi > 70:
            analysis['rsi_signal'] = 'overbought'
        elif market_data.rsi < 30:
            analysis['rsi_signal'] = 'oversold'
        else:
            analysis['rsi_signal'] = 'neutral'
        
        # MACD analysis
        if market_data.macd > market_data.macd_signal:
            analysis['macd_signal'] = 'bullish'
        else:
            analysis['macd_signal'] = 'bearish'
        
        # Stochastic analysis
        if market_data.stochastic_k > 80:
            analysis['stochastic_signal'] = 'overbought'
        elif market_data.stochastic_k < 20:
            analysis['stochastic_signal'] = 'oversold'
        else:
            analysis['stochastic_signal'] = 'neutral'
        
        return analysis
    
    def _combine_timeframe_analyses(self, timeframe_analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Combine analyses from multiple timeframes"""
        combined = {
            'overall_signal': 'neutral',
            'strength': 0.0,
            'timeframe_agreement': 0.0
        }
        
        # Calculate agreement between timeframes
        signals = []
        for timeframe, analysis in timeframe_analysis.items():
            if analysis['rsi_signal'] == 'overbought' or analysis['macd_signal'] == 'bearish':
                signals.append('sell')
            elif analysis['rsi_signal'] == 'oversold' or analysis['macd_signal'] == 'bullish':
                signals.append('buy')
            else:
                signals.append('neutral')
        
        # Determine overall signal
        buy_count = signals.count('buy')
        sell_count = signals.count('sell')
        
        if buy_count > sell_count and buy_count >= len(signals) * 0.6:
            combined['overall_signal'] = 'buy'
            combined['strength'] = buy_count / len(signals)
        elif sell_count > buy_count and sell_count >= len(signals) * 0.6:
            combined['overall_signal'] = 'sell'
            combined['strength'] = sell_count / len(signals)
        
        combined['timeframe_agreement'] = max(buy_count, sell_count) / len(signals)
        
        return combined
    
    def _recognize_patterns(self, market_data: MarketData) -> List[str]:
        """Recognize chart patterns"""
        patterns = []
        
        # Simple pattern recognition (mock)
        recent_highs = [market_data.high] * 5  # Mock recent highs
        recent_lows = [market_data.low] * 5    # Mock recent lows
        
        # Head and shoulders
        if len(recent_highs) >= 3:
            if (recent_highs[-2] > recent_highs[-1] and 
                recent_highs[-2] > recent_highs[-3]):
                patterns.append("potential_head_and_shoulders")
        
        # Double bottom
        if len(recent_lows) >= 2:
            if abs(recent_lows[-1] - recent_lows[-2]) < market_data.atr * 0.5:
                patterns.append("potential_double_bottom")
        
        return patterns
    
    def _calculate_support_resistance(self, market_data: MarketData) -> Dict[str, List[float]]:
        """Calculate support and resistance levels"""
        # Mock implementation
        current_price = market_data.close
        atr = market_data.atr
        
        support_levels = [
            current_price - atr * 1,
            current_price - atr * 2,
            current_price - atr * 3
        ]
        
        resistance_levels = [
            current_price + atr * 1,
            current_price + atr * 2,
            current_price + atr * 3
        ]
        
        return {
            'support': support_levels,
            'resistance': resistance_levels
        }
    
    def _calculate_technical_confidence(self, market_data: MarketData, 
                                      combined_analysis: Dict[str, Any]) -> float:
        """Calculate confidence in technical analysis"""
        confidence = 0.6  # Base confidence
        
        # Adjust based on signal strength
        confidence += combined_analysis['strength'] * 0.3
        
        # Adjust based on timeframe agreement
        confidence += combined_analysis['timeframe_agreement'] * 0.2
        
        # Adjust based on market conditions
        if market_data.atr > market_data.close * 0.02:  # High volatility
            confidence -= 0.1
        
        return min(1.0, confidence)
    
    def _generate_technical_reasoning(self, combined_analysis: Dict[str, Any], 
                                    patterns: List[str]) -> List[str]:
        """Generate reasoning for technical analysis"""
        reasoning = []
        
        if combined_analysis['overall_signal'] == 'buy':
            reasoning.append(f"Buy signal with {combined_analysis['strength']:.2f} strength")
        elif combined_analysis['overall_signal'] == 'sell':
            reasoning.append(f"Sell signal with {combined_analysis['strength']:.2f} strength")
        else:
            reasoning.append("Neutral technical signals")
        
        if combined_analysis['timeframe_agreement'] > 0.7:
            reasoning.append("Strong agreement across timeframes")
        
        for pattern in patterns:
            reasoning.append(f"Pattern detected: {pattern}")
        
        return reasoning
    
    async def generate_signal(self, analysis: Dict[str, Any]) -> Optional[TradingSignal]:
        """Generate trading signal based on technical analysis"""
        combined_analysis = analysis['combined_analysis']
        confidence = analysis['confidence']
        
        if confidence < self.confidence_threshold:
            return None
        
        # Map technical signal to trading signal
        if combined_analysis['overall_signal'] == 'buy':
            signal_type = SignalType.BUY
        elif combined_analysis['overall_signal'] == 'sell':
            signal_type = SignalType.SELL
        else:
            return None
        
        signal = TradingSignal(
            symbol="",
            signal_type=signal_type,
            confidence=confidence,
            strategy_id=f"technical_{self.agent_id}",
            agent_id=self.agent_id,
            timestamp=datetime.now(),
            entry_price=0.0,
            stop_loss=0.0,
            take_profit=0.0,
            position_size=0.0,
            reasoning=analysis['reasoning']
        )
        
        return signal

class RiskManagementAgent(BaseEnhancedAgent):
    """Advanced risk management agent"""
    
    def __init__(self, agent_id: str = "risk_agent"):
        super().__init__(agent_id, {
            'model_name': 'risk-analyzer',
            'max_tokens': 1024,
            'temperature': 0.1
        })
        self.var_confidence = 0.95
        self.max_position_size = 0.1
        self.max_daily_loss = 0.05
        self.risk_per_trade = 0.02
        
    async def analyze(self, market_data: MarketData, context: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze risk factors"""
        
        # Market risk analysis
        market_risk = self._analyze_market_risk(market_data)
        
        # Position risk analysis
        position_risk = self._analyze_position_risk(market_data, context)
        
        # Liquidity risk analysis
        liquidity_risk = self._analyze_liquidity_risk(market_data)
        
        # Correlation risk analysis
        correlation_risk = self._analyze_correlation_risk(market_data, context)
        
        # VaR calculation
        var_estimate = self._calculate_var(market_data, context)
        
        analysis = {
            'market_risk': market_risk,
            'position_risk': position_risk,
            'liquidity_risk': liquidity_risk,
            'correlation_risk': correlation_risk,
            'var_estimate': var_estimate,
            'overall_risk_score': self._calculate_overall_risk_score(market_risk, position_risk),
            'recommended_position_size': self._calculate_position_size(market_data, context),
            'confidence': 0.9,  # Risk analysis is highly reliable
            'reasoning': self._generate_risk_reasoning(market_risk, position_risk),
            'timestamp': datetime.now()
        }
        
        self.last_analysis = analysis
        return analysis
    
    def _analyze_market_risk(self, market_data: MarketData) -> Dict[str, Any]:
        """Analyze market risk factors"""
        risk_factors = {}
        
        # Volatility risk
        volatility = market_data.atr / market_data.close
        risk_factors['volatility'] = volatility
        risk_factors['volatility_risk'] = 'high' if volatility > 0.05 else 'medium' if volatility > 0.02 else 'low'
        
        # Price risk (distance from support/resistance)
        price_level_risk = self._calculate_price_level_risk(market_data)
        risk_factors['price_level_risk'] = price_level_risk
        
        # Trend risk
        trend_strength = abs(market_data.close - market_data.sma_20) / market_data.sma_20
        risk_factors['trend_risk'] = 'high' if trend_strength > 0.1 else 'medium' if trend_strength > 0.05 else 'low'
        
        return risk_factors
    
    def _analyze_position_risk(self, market_data: MarketData, context: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze position-specific risk factors"""
        risk_factors = {}
        
        # Portfolio exposure
        current_exposure = context.get('current_exposure', 0.0)
        risk_factors['portfolio_exposure'] = current_exposure
        risk_factors['exposure_risk'] = 'high' if current_exposure > 0.5 else 'medium' if current_exposure > 0.3 else 'low'
        
        # Correlation with existing positions
        correlation_risk = context.get('correlation_risk', 0.0)
        risk_factors['correlation_risk'] = correlation_risk
        
        return risk_factors
    
    def _analyze_liquidity_risk(self, market_data: MarketData) -> Dict[str, Any]:
        """Analyze liquidity risk"""
        risk_factors = {}
        
        # Volume-based liquidity
        avg_volume = market_data.volume  # Simplified
        risk_factors['volume_liquidity'] = 'high' if avg_volume > 1000000 else 'medium' if avg_volume > 100000 else 'low'
        
        # Spread-based liquidity
        spread_percentage = market_data.spread / market_data.close
        risk_factors['spread_liquidity'] = 'high' if spread_percentage < 0.001 else 'medium' if spread_percentage < 0.005 else 'low'
        
        return risk_factors
    
    def _analyze_correlation_risk(self, market_data: MarketData, context: Dict[str, Any]) -> float:
        """Analyze correlation risk with other positions"""
        # Mock implementation
        return random.uniform(0.0, 0.5)
    
    def _calculate_var(self, market_data: MarketData, context: Dict[str, Any]) -> float:
        """Calculate Value at Risk"""
        # Simplified VaR calculation
        volatility = market_data.atr / market_data.close
        position_size = context.get('proposed_position_size', 0.1)
        
        # 1-day 95% VaR
        var_95 = 1.645 * volatility * position_size
        
        return var_95
    
    def _calculate_price_level_risk(self, market_data: MarketData) -> str:
        """Calculate risk based on price levels"""
        current_price = market_data.close
        
        # Distance from support/resistance (mock)
        support_distance = 0.02  # 2% to support
        resistance_distance = 0.015  # 1.5% to resistance
        
        if resistance_distance < 0.01:  # Very close to resistance
            return 'high'
        elif support_distance < 0.01:   # Very close to support
            return 'low'
        else:
            return 'medium'
    
    def _calculate_overall_risk_score(self, market_risk: Dict[str, Any], 
                                    position_risk: Dict[str, Any]) -> float:
        """Calculate overall risk score (0-1)"""
        # Combine various risk factors
        risk_score = 0.5  # Base risk
        
        # Market risk contribution
        if market_risk['volatility_risk'] == 'high':
            risk_score += 0.2
        elif market_risk['volatility_risk'] == 'medium':
            risk_score += 0.1
        
        # Position risk contribution
        if position_risk['exposure_risk'] == 'high':
            risk_score += 0.3
        elif position_risk['exposure_risk'] == 'medium':
            risk_score += 0.15
        
        return min(1.0, risk_score)
    
    def _calculate_position_size(self, market_data: MarketData, context: Dict[str, Any]) -> float:
        """Calculate optimal position size based on risk"""
        # Base position size from configuration
        base_position_size = config_manager.get('trading.risk_per_trade', 0.02)
        
        # Adjust based on volatility
        volatility = market_data.atr / market_data.close
        volatility_adjustment = min(1.0, 0.02 / volatility) if volatility > 0 else 1.0
        
        # Adjust based on portfolio exposure
        current_exposure = context.get('current_exposure', 0.0)
        exposure_adjustment = max(0.5, 1.0 - current_exposure)
        
        # Calculate final position size
        position_size = base_position_size * volatility_adjustment * exposure_adjustment
        
        return min(position_size, self.max_position_size)
    
    def _generate_risk_reasoning(self, market_risk: Dict[str, Any], 
                               position_risk: Dict[str, Any]) -> List[str]:
        """Generate risk reasoning"""
        reasoning = []
        
        reasoning.append(f"Market volatility: {market_risk['volatility_risk']}")
        reasoning.append(f"Portfolio exposure: {position_risk['exposure_risk']}")
        
        return reasoning
    
    async def generate_signal(self, analysis: Dict[str, Any]) -> Optional[TradingSignal]:
        """Risk agent doesn't generate signals directly"""
        return None
    
    def validate_signal(self, signal: TradingSignal, market_data: MarketData) -> Dict[str, Any]:
        """Validate trading signal against risk criteria"""
        validation = {
            'is_valid': True,
            'risk_score': 0.0,
            'recommended_position_size': 0.0,
            'adjustments_needed': [],
            'warnings': []
        }
        
        # Calculate risk score
        risk_analysis = self.last_analysis
        if risk_analysis:
            validation['risk_score'] = risk_analysis['overall_risk_score']
            validation['recommended_position_size'] = risk_analysis['recommended_position_size']
        
        # Validate position size
        max_position_size = config_manager.get('trading.max_position_size', 0.1)
        if signal.position_size > max_position_size:
            validation['is_valid'] = False
            validation['adjustments_needed'].append(f"Position size exceeds maximum: {signal.position_size} > {max_position_size}")
        
        # Validate risk per trade
        max_risk_per_trade = config_manager.get('trading.risk_per_trade', 0.02)
        trade_risk = abs(signal.entry_price - signal.stop_loss) / signal.entry_price * signal.position_size
        if trade_risk > max_risk_per_trade:
            validation['is_valid'] = False
            validation['adjustments_needed'].append(f"Trade risk exceeds maximum: {trade_risk} > {max_risk_per_trade}")
        
        # Risk warnings
        if validation['risk_score'] > 0.7:
            validation['warnings'].append("High risk environment detected")
        
        return validation

class StrategyEvolutionAgent(BaseEnhancedAgent):
    """Genetic algorithm-powered strategy evolution agent"""
    
    def __init__(self, agent_id: str = "evolution_agent"):
        super().__init__(agent_id, {
            'model_name': 'strategy-evolver',
            'max_tokens': 4096,
            'temperature': 0.4
        })
        self.population_size = 50
        self.generations = 100
        self.mutation_rate = 0.1
        self.crossover_rate = 0.8
        self.elite_size = 5
        
        # Strategy population
        self.strategy_population = []
        self.generation_history = []
        
    async def analyze(self, market_data: MarketData, context: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze market conditions for strategy optimization"""
        
        # Market regime detection
        market_regime = self._detect_market_regime(market_data)
        
        # Volatility regime
        volatility_regime = self._detect_volatility_regime(market_data)
        
        # Trend strength analysis
        trend_analysis = self._analyze_trend_strength(market_data)
        
        # Generate optimal strategy for current conditions
        optimal_strategy = await self._generate_optimal_strategy(
            market_regime, volatility_regime, trend_analysis
        )
        
        analysis = {
            'market_regime': market_regime,
            'volatility_regime': volatility_regime,
            'trend_analysis': trend_analysis,
            'optimal_strategy': optimal_strategy,
            'strategy_fitness': self._calculate_strategy_fitness(optimal_strategy, market_data),
            'confidence': 0.85,  # High confidence for strategy evolution
            'reasoning': self._generate_strategy_reasoning(optimal_strategy),
            'timestamp': datetime.now()
        }
        
        self.last_analysis = analysis
        return analysis
    
    def _detect_market_regime(self, market_data: MarketData) -> str:
        """Detect current market regime"""
        # Calculate trend strength
        sma_distance = abs(market_data.close - market_data.sma_50) / market_data.sma_50
        
        if sma_distance > 0.1:
            return 'trending'
        elif sma_distance < 0.03:
            return 'ranging'
        else:
            return 'mixed'
    
    def _detect_volatility_regime(self, market_data: MarketData) -> str:
        """Detect volatility regime"""
        volatility = market_data.atr / market_data.close
        
        if volatility > 0.05:
            return 'high'
        elif volatility < 0.02:
            return 'low'
        else:
            return 'medium'
    
    def _analyze_trend_strength(self, market_data: MarketData) -> Dict[str, Any]:
        """Analyze trend strength"""
        analysis = {
            'short_term_trend': 'neutral',
            'medium_term_trend': 'neutral',
            'long_term_trend': 'neutral',
            'trend_strength': 0.0
        }
        
        # Short-term trend (EMA-based)
        if market_data.ema_12 > market_data.ema_26:
            analysis['short_term_trend'] = 'bullish'
        else:
            analysis['short_term_trend'] = 'bearish'
        
        # Medium-term trend (SMA-based)
        if market_data.close > market_data.sma_20:
            analysis['medium_term_trend'] = 'bullish'
        else:
            analysis['medium_term_trend'] = 'bearish'
        
        # Trend strength
        trend_strength = abs(market_data.close - market_data.sma_20) / market_data.sma_20
        analysis['trend_strength'] = trend_strength
        
        return analysis
    
    async def _generate_optimal_strategy(self, market_regime: str, 
                                       volatility_regime: str, 
                                       trend_analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Generate optimal strategy for current market conditions"""
        
        # Strategy template based on market conditions
        if market_regime == 'trending':
            if trend_analysis['medium_term_trend'] == 'bullish':
                strategy_template = {
                    'type': StrategyType.TREND_FOLLOWING,
                    'entry_condition': 'breakout_above_resistance',
                    'exit_condition': 'trend_reversal',
                    'indicators': ['sma', 'macd', 'atr'],
                    'risk_management': 'trailing_stop'
                }
            else:
                strategy_template = {
                    'type': StrategyType.TREND_FOLLOWING,
                    'entry_condition': 'breakdown_below_support',
                    'exit_condition': 'trend_reversal',
                    'indicators': ['sma', 'macd', 'atr'],
                    'risk_management': 'trailing_stop'
                }
        elif market_regime == 'ranging':
            strategy_template = {
                'type': StrategyType.MEAN_REVERSION,
                'entry_condition': 'oversold_oversold',
                'exit_condition': 'mean_reversion',
                'indicators': ['rsi', 'stochastic', 'bollinger_bands'],
                'risk_management': 'fixed_targets'
            }
        else:
            # Mixed regime - use momentum strategy
            strategy_template = {
                'type': StrategyType.MOMENTUM,
                'entry_condition': 'momentum_confirmation',
                'exit_condition': 'momentum_loss',
                'indicators': ['rsi', 'macd', 'volume'],
                'risk_management': 'hybrid'
            }
        
        # Adjust for volatility
        if volatility_regime == 'high':
            strategy_template['position_size_multiplier'] = 0.5
            strategy_template['wider_stops'] = True
        elif volatility_regime == 'low':
            strategy_template['position_size_multiplier'] = 1.5
            strategy_template['tighter_targets'] = True
        
        return strategy_template
    
    def _calculate_strategy_fitness(self, strategy: Dict[str, Any], 
                                  market_data: MarketData) -> float:
        """Calculate fitness score for strategy"""
        # Mock fitness calculation
        base_fitness = 0.5
        
        # Adjust based on market conditions match
        if strategy['type'] == StrategyType.TREND_FOLLOWING:
            base_fitness += 0.2
        elif strategy['type'] == StrategyType.MEAN_REVERSION:
            base_fitness += 0.15
        
        return min(1.0, base_fitness)
    
    def _generate_strategy_reasoning(self, strategy: Dict[str, Any]) -> List[str]:
        """Generate reasoning for strategy selection"""
        reasoning = []
        
        reasoning.append(f"Selected strategy type: {strategy['type'].value}")
        reasoning.append(f"Entry condition: {strategy['entry_condition']}")
        reasoning.append(f"Risk management: {strategy['risk_management']}")
        
        if 'position_size_multiplier' in strategy:
            reasoning.append(f"Position size adjustment: {strategy['position_size_multiplier']}x")
        
        return reasoning
    
    async def generate_signal(self, analysis: Dict[str, Any]) -> Optional[TradingSignal]:
        """Generate signal based on evolved strategy"""
        optimal_strategy = analysis['optimal_strategy']
        confidence = analysis['confidence']
        
        if confidence < self.confidence_threshold:
            return None
        
        # Determine signal based on strategy type
        if optimal_strategy['type'] == StrategyType.TREND_FOLLOWING:
            signal_type = SignalType.BUY  # Simplified
        elif optimal_strategy['type'] == StrategyType.MEAN_REVERSION:
            signal_type = SignalType.BUY  # Simplified
        else:
            signal_type = SignalType.BUY
        
        signal = TradingSignal(
            symbol="",
            signal_type=signal_type,
            confidence=confidence,
            strategy_id=f"evolved_{optimal_strategy['type'].value}",
            agent_id=self.agent_id,
            timestamp=datetime.now(),
            entry_price=0.0,
            stop_loss=0.0,
            take_profit=0.0,
            position_size=0.0,
            reasoning=analysis['reasoning'],
            metadata={'strategy_type': optimal_strategy['type'].value}
        )
        
        return signal
    
    def evolve_strategies(self, performance_data: List[StrategyPerformance]) -> List[Dict[str, Any]]:
        """Evolve strategies using genetic algorithm"""
        # Sort strategies by performance
        sorted_strategies = sorted(performance_data, 
                                 key=lambda x: x.sharpe_ratio, 
                                 reverse=True)
        
        # Select elite strategies
        elite_strategies = sorted_strategies[:self.elite_size]
        
        # Create new population
        new_population = []
        
        # Keep elite strategies
        for strategy in elite_strategies:
            new_population.append(self._strategy_to_genome(strategy))
        
        # Generate offspring through crossover and mutation
        while len(new_population) < self.population_size:
            parent1 = random.choice(elite_strategies)
            parent2 = random.choice(elite_strategies)
            
            if random.random() < self.crossover_rate:
                child = self._crossover_strategies(parent1, parent2)
            else:
                child = self._strategy_to_genome(random.choice([parent1, parent2]))
            
            # Apply mutation
            if random.random() < self.mutation_rate:
                child = self._mutate_strategy(child)
            
            new_population.append(child)
        
        return new_population
    
    def _strategy_to_genome(self, strategy_performance: StrategyPerformance) -> Dict[str, Any]:
        """Convert strategy to genome representation"""
        return {
            'strategy_id': strategy_performance.strategy_id,
            'fitness': strategy_performance.sharpe_ratio,
            'parameters': self._extract_strategy_parameters(strategy_performance)
        }
    
    def _extract_strategy_parameters(self, strategy_performance: StrategyPerformance) -> Dict[str, Any]:
        """Extract strategy parameters for evolution"""
        return {
            'stop_loss_multiplier': random.uniform(1.5, 3.0),
            'take_profit_multiplier': random.uniform(1.0, 2.5),
            'rsi_period': random.randint(10, 30),
            'macd_fast': random.randint(8, 16),
            'macd_slow': random.randint(20, 40)
        }
    
    def _crossover_strategies(self, parent1: StrategyPerformance, 
                            parent2: StrategyPerformance) -> Dict[str, Any]:
        """Perform crossover between two strategies"""
        genome1 = self._strategy_to_genome(parent1)
        genome2 = self._strategy_to_genome(parent2)
        
        child = {
            'strategy_id': f"child_{hashlib.md5(str(time.time()).encode()).hexdigest()[:8]}",
            'fitness': 0.0,
            'parameters': {}
        }
        
        # Single-point crossover
        crossover_point = random.randint(1, len(genome1['parameters']) - 1)
        param_keys = list(genome1['parameters'].keys())
        
        for i, key in enumerate(param_keys):
            if i < crossover_point:
                child['parameters'][key] = genome1['parameters'][key]
            else:
                child['parameters'][key] = genome2['parameters'][key]
        
        return child
    
    def _mutate_strategy(self, genome: Dict[str, Any]) -> Dict[str, Any]:
        """Apply mutation to strategy genome"""
        mutated = genome.copy()
        mutated['parameters'] = genome['parameters'].copy()
        
        # Randomly mutate one parameter
        param_to_mutate = random.choice(list(genome['parameters'].keys()))
        
        if 'multiplier' in param_to_mutate:
            mutated['parameters'][param_to_mutate] *= random.uniform(0.8, 1.2)
        elif 'period' in param_to_mutate or 'fast' in param_to_mutate or 'slow' in param_to_mutate:
            mutated['parameters'][param_to_mutate] += random.randint(-5, 5)
        
        return mutated

class ConsensusEngine:
    """Multi-agent consensus engine"""
    
    def __init__(self):
        self.agents = {}
        self.consensus_history = []
        self.weights = {
            'sentiment': 0.25,
            'technical': 0.35,
            'risk': 0.20,
            'evolution': 0.20
        }
        
    def register_agent(self, agent: BaseEnhancedAgent) -> None:
        """Register an agent with the consensus engine"""
        self.agents[agent.agent_id] = agent
    
    async def get_consensus(self, market_data: MarketData, 
                          context: Dict[str, Any] = None) -> Dict[str, Any]:
        """Get consensus decision from all agents"""
        
        if context is None:
            context = {}
        
        # Collect analyses from all agents
        analyses = {}
        signals = {}
        
        for agent_id, agent in self.agents.items():
            try:
                # Get analysis from agent
                analysis = await agent.analyze(market_data, context)
                analyses[agent_id] = analysis
                
                # Generate signal if applicable
                signal = await agent.generate_signal(analysis)
                if signal:
                    signals[agent_id] = signal
                    
            except Exception as e:
                print(f"Error in agent {agent_id}: {e}")
                continue
        
        # Calculate weighted consensus
        consensus = self._calculate_weighted_consensus(analyses, signals)
        
        # Record consensus
        self.consensus_history.append({
            'timestamp': datetime.now(),
            'market_data': market_data,
            'analyses': analyses,
            'signals': signals,
            'consensus': consensus
        })
        
        return consensus
    
    def _calculate_weighted_consensus(self, analyses: Dict[str, Any], 
                                    signals: Dict[str, TradingSignal]) -> Dict[str, Any]:
        """Calculate weighted consensus from agent signals"""
        
        if not signals:
            return {
                'consensus_signal': SignalType.HOLD,
                'consensus_confidence': 0.0,
                'agent_votes': {},
                'weighted_score': 0.0,
                'reasoning': ['No signals generated']
            }
        
        # Calculate weighted scores
        buy_score = 0.0
        sell_score = 0.0
        agent_votes = {}
        
        for agent_id, signal in signals.items():
            agent_weight = self.weights.get(agent_id.split('_')[0], 0.25)
            
            if signal.signal_type in [SignalType.BUY, SignalType.STRONG_BUY]:
                buy_score += signal.confidence * agent_weight
            elif signal.signal_type in [SignalType.SELL, SignalType.STRONG_SELL]:
                sell_score += signal.confidence * agent_weight
            
            agent_votes[agent_id] = {
                'signal': signal.signal_type.value,
                'confidence': signal.confidence,
                'weight': agent_weight
            }
        
        # Determine consensus
        weighted_score = buy_score - sell_score
        
        if weighted_score > 0.3:
            consensus_signal = SignalType.BUY
            consensus_confidence = min(1.0, weighted_score)
        elif weighted_score < -0.3:
            consensus_signal = SignalType.SELL
            consensus_confidence = min(1.0, abs(weighted_score))
        else:
            consensus_signal = SignalType.HOLD
            consensus_confidence = 0.0
        
        # Generate reasoning
        reasoning = self._generate_consensus_reasoning(weighted_score, agent_votes)
        
        return {
            'consensus_signal': consensus_signal,
            'consensus_confidence': consensus_confidence,
            'agent_votes': agent_votes,
            'weighted_score': weighted_score,
            'reasoning': reasoning,
            'signals': signals
        }
    
    def _generate_consensus_reasoning(self, weighted_score: float, 
                                    agent_votes: Dict[str, Any]) -> List[str]:
        """Generate reasoning for consensus decision"""
        reasoning = []
        
        if weighted_score > 0.3:
            reasoning.append(f"Strong buy consensus (score: {weighted_score:.3f})")
        elif weighted_score > 0.1:
            reasoning.append(f"Moderate buy consensus (score: {weighted_score:.3f})")
        elif weighted_score < -0.3:
            reasoning.append(f"Strong sell consensus (score: {weighted_score:.3f})")
        elif weighted_score < -0.1:
            reasoning.append(f"Moderate sell consensus (score: {weighted_score:.3f})")
        else:
            reasoning.append(f"Neutral consensus (score: {weighted_score:.3f})")
        
        # Add agent contributions
        for agent_id, vote in agent_votes.items():
            reasoning.append(f"{agent_id}: {vote['signal']} (confidence: {vote['confidence']:.2f})")
        
        return reasoning
    
    def update_agent_weights(self, performance_updates: Dict[str, float]) -> None:
        """Update agent weights based on performance"""
        for agent_type, performance in performance_updates.items():
            if agent_type in self.weights:
                # Adjust weight based on performance
                adjustment = (performance - 0.5) * 0.1  # Scale adjustment
                self.weights[agent_type] = max(0.1, min(0.5, self.weights[agent_type] + adjustment))
        
        # Normalize weights
        total_weight = sum(self.weights.values())
        for agent_type in self.weights:
            self.weights[agent_type] /= total_weight

# Global consensus engine instance
consensus_engine = ConsensusEngine()

# Initialize agents
def initialize_agents():
    """Initialize all AI agents"""
    sentiment_agent = SentimentAnalysisAgent()
    technical_agent = TechnicalAnalysisAgent()
    risk_agent = RiskManagementAgent()
    evolution_agent = StrategyEvolutionAgent()
    
    # Register agents with consensus engine
    consensus_engine.register_agent(sentiment_agent)
    consensus_engine.register_agent(technical_agent)
    consensus_engine.register_agent(risk_agent)
    consensus_engine.register_agent(evolution_agent)
    
    return {
        'sentiment': sentiment_agent,
        'technical': technical_agent,
        'risk': risk_agent,
        'evolution': evolution_agent,
        'consensus': consensus_engine
    }

if __name__ == "__main__":
    # Test agent system
    print("=== Enhanced AI Agent System Test ===")
    
    agents = initialize_agents()
    
    # Create mock market data
    market_data = MarketData(
        symbol="BTC/USDT",
        timestamp=datetime.now(),
        open=45000.0,
        high=46000.0,
        low=44500.0,
        close=45500.0,
        volume=1000.5,
        quote_volume=45500000.0,
        trades=15000,
        bid=45499.0,
        ask=45501.0,
        spread=2.0,
        sma_20=45200.0,
        sma_50=44800.0,
        ema_12=45400.0,
        ema_26=45300.0,
        rsi=65.0,
        macd=150.0,
        macd_signal=100.0,
        bollinger_upper=46000.0,
        bollinger_lower=44400.0,
        bollinger_middle=45200.0,
        atr=500.0,
        stochastic_k=75.0,
        stochastic_d=70.0,
        sentiment_score=0.3,
        news_sentiment=0.2,
        social_sentiment=0.4,
        on_chain_metrics={'whale_transactions': 5}
    )
    
    async def test_agents():
        # Test sentiment agent
        sentiment_analysis = await agents['sentiment'].analyze(market_data, {})
        print(f"Sentiment Analysis: {sentiment_analysis['sentiment_score']:.3f}")
        
        # Test technical agent
        technical_analysis = await agents['technical'].analyze(market_data, {})
        print(f"Technical Analysis: {technical_analysis['combined_analysis']['overall_signal']}")
        
        # Test consensus engine
        consensus = await agents['consensus'].get_consensus(market_data)
        print(f"Consensus Signal: {consensus['consensus_signal'].value}")
        print(f"Consensus Confidence: {consensus['consensus_confidence']:.3f}")
    
    asyncio.run(test_agents())

# >>>>>>>>>>>>>>>  APPEND TO YOUR EXISTING FILE  <<<<<<<<<<<<<<<<<<<
# 1)  High-level wrapper that GUI expects
class EnhancedAgentSystem:
    """
    Life-cycle wrapper:
    - owns consensus engine
    - starts background async loop that feeds mock candles every 5 s
    - exposes start_paper_trading() / start_live_trading() / stop() / is_running()
    """
    def __init__(self, config_manager_instance):
        self.cfg            = config_manager_instance
        self.agents_dict    = initialize_agents()   # your original function
        self.running        = False
        self.loop           = None
        self.feed_task      = None
        self.executor       = ThreadPoolExecutor(max_workers=2)
        # callback that GUI can register to receive consensus dicts
        self.signal_callback = None

    # --------------------  life-cycle  --------------------
    def initialize_agents(self):          # explicit alias
        return self.agents_dict

    def start_paper_trading(self):
        if self.running: return
        self.running = True
        self.loop   = asyncio.new_event_loop()
        self.feed_task = self.loop.create_task(self._mock_feed_loop())
        self.executor.submit(self._run_loop)

    def start_live_trading(self):
        # same skeleton – later plug real exchange
        self.start_paper_trading()

    def stop(self):
        if not self.running: return
        self.running = False
        if self.feed_task: self.feed_task.cancel()
        if self.loop and self.loop.is_running():
            self.loop.call_soon_threadsafe(self.loop.stop)
        self.executor.shutdown(wait=False)

    def is_running(self) -> bool:
        return self.running

    # --------------------  internal loop  --------------------
    def _run_loop(self):
        asyncio.set_event_loop(self.loop)
        try:
            self.loop.run_until_complete(self.feed_task)
        except asyncio.CancelledError:
            pass
        finally:
            self.loop.close()

    async def _mock_feed_loop(self):
        """Generate endless mock 1-min candles and push to consensus."""
        symbol = self.cfg.get('trading.trading_pairs', ['BTC/USDT'])[0]
        close  = 45000
        while self.running:
            open_p  = close + random.uniform(-200, 200)
            high_p  = max(open_p, close) + random.uniform(0, 300)
            low_p   = min(open_p, close) - random.uniform(0, 300)
            close   = open_p + random.uniform(-150, 150)
            md      = MarketData(
                symbol=symbol,
                timestamp=datetime.utcnow(),
                open=open_p, high=high_p, low=low_p, close=close,
                volume=random.uniform(800, 1200),
                quote_volume=close * 1000,
                trades=int(random.uniform(8000, 15000)),
                bid=close - 1, ask=close + 1, spread=2,
                rsi=random.uniform(30, 70),
                macd=random.uniform(-200, 200),
                macd_signal=random.uniform(-150, 150),
                atr=random.uniform(300, 700),
                stochastic_k=random.uniform(10, 90),
                stochastic_d=random.uniform(10, 90),
                sentiment_score=random.uniform(-0.4, 0.4),
                news_sentiment=random.uniform(-0.3, 0.3),
                social_sentiment=random.uniform(-0.3, 0.3),
                on_chain_metrics={'whale_transactions': int(random.uniform(-15, 15))}
            )
            consensus = await self.agents_dict['consensus'].get_consensus(md, {'current_exposure': 0.0})
            if self.signal_callback:
                self.signal_callback(consensus)
            await asyncio.sleep(5)   # new candle every 5 s for demo

# 2)  quick access for GUI import
__all__ = ['EnhancedAgentSystem', 'initialize_agents', 'consensus_engine']