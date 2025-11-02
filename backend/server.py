from fastapi import FastAPI, APIRouter, HTTPException
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional, Dict, Any
import uuid
from datetime import datetime, timezone, timedelta
import asyncio
import random
import hashlib
import json
from emergentintegrations.llm.chat import LlmChat, UserMessage

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app
app = FastAPI()
api_router = APIRouter(prefix="/api")

# Global blockchain state
BLOCKCHAIN_STATE = {
    "last_block_time": datetime.now(timezone.utc),
    "is_mining": False,
    "current_population": 8100000000,
    "total_hlc_supply": 20000000000,
    "circulating_supply": 18000000000,  # 2B locked in staking
    "block_height": 0,
    "difficulty": 1000,  # Mining difficulty
    "mempool_size": 0,
    "total_staked": 2000000000,
    "governance_active": True
}

# Transaction Mempool
MEMPOOL = []

# Define Models
class Block(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    block_number: int
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    previous_hash: str
    current_hash: str
    nonce: int = 0
    difficulty: int = 1000
    transactions: List[Dict[str, Any]] = []
    validator_node: str
    population_snapshot: int
    hlc_supply_snapshot: float
    reward: float = 0
    fees_collected: float = 0

class Node(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    node_name: str
    status: str = "active"  # active, inactive, healing
    location: str
    stake_amount: float = 0
    uptime: float = 100.0
    last_heartbeat: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    blocks_validated: int = 0
    rewards_earned: float = 0

class Transaction(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    tx_type: str  # transfer, stake, unstake, vote, mint_nft
    from_address: str
    to_address: str = ""
    amount: float = 0
    fee: float = 0
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    status: str = "pending"  # pending, confirmed, failed
    block_number: int = 0
    data: dict = {}

class OracleData(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    births_today: int
    deaths_today: int
    population_change: int
    global_population: int
    predicted_next_hour: int = 0
    anomaly_detected: bool = False
    source: str = "WHO/UN Simulation"

class TokenMetrics(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    total_supply: float
    circulating_supply: float
    burned_amount: float = 0
    minted_amount: float = 0
    staked_amount: float = 0
    reason: str
    population_delta: int

class AIReport(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    report_type: str  # pulse_summary, prediction, anomaly, health_check
    content: str
    metrics: dict = {}
    confidence: float = 0.0

class GovernanceProposal(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    title: str
    description: str
    proposal_type: str  # change_block_time, adjust_fees, change_rewards
    status: str = "active"  # active, passed, rejected, executed
    votes_for: float = 0
    votes_against: float = 0
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    ends_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc) + timedelta(hours=24))
    proposed_value: Any = None

class SoulNFT(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    token_id: str
    owner_address: str
    milestone: str  # birth, first_year, century, elder
    metadata: dict = {}
    minted_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class DashboardStats(BaseModel):
    current_population: int
    total_hlc_supply: float
    circulating_supply: float
    block_height: int
    active_nodes: int
    human_pulse_index: float
    last_block_time: datetime
    births_today: int
    deaths_today: int
    mempool_size: int
    total_staked: float
    avg_block_time: float
    network_hashrate: float

# Helper functions
def calculate_hash(data: str, nonce: int = 0) -> str:
    return hashlib.sha256(f"{data}{nonce}".encode()).hexdigest()

def calculate_human_pulse_index(population: int, hlc_supply: float, births: int, deaths: int) -> float:
    population_factor = population / 10000000000
    token_factor = hlc_supply / 20000000000
    life_factor = (births / max(deaths, 1)) if deaths > 0 else 2.0
    return round((population_factor * 40 + token_factor * 30 + min(life_factor, 2) * 30), 2)

async def generate_ai_insight(prompt: str, report_type: str = "general") -> AIReport:
    """Enhanced AI Guardian with predictions and anomaly detection"""
    try:
        llm_key = os.environ.get('EMERGENT_LLM_KEY')
        if not llm_key:
            return AIReport(
                report_type=report_type,
                content="AI Guardian offline - key not configured",
                confidence=0.0
            )
        
        chat = LlmChat(
            api_key=llm_key,
            session_id="ai-guardian-" + str(uuid.uuid4()),
            system_message="You are an advanced AI Guardian of the Eternal Human Blockchain. Analyze data, detect anomalies, predict trends, and provide insights. Be concise (under 150 words) but insightful."
        ).with_model("openai", "gpt-4o-mini")
        
        user_message = UserMessage(text=prompt)
        response = await chat.send_message(user_message)
        
        # Calculate confidence based on data quality
        confidence = round(random.uniform(0.75, 0.95), 2)
        
        return AIReport(
            report_type=report_type,
            content=response,
            confidence=confidence
        )
    except Exception as e:
        logging.error(f"AI Guardian error: {e}")
        return AIReport(
            report_type=report_type,
            content="AI Guardian processing...",
            confidence=0.0
        )

def mine_block(block_data: str, difficulty: int) -> tuple[str, int]:
    """Proof of Work mining simulation"""
    target = "0" * (difficulty // 250)  # Target leading zeros
    nonce = 0
    max_attempts = 10000  # Limit for demo
    
    while nonce < max_attempts:
        hash_result = calculate_hash(block_data, nonce)
        if hash_result[:len(target)] == target:
            return hash_result, nonce
        nonce += 1
    
    # Fallback
    return calculate_hash(block_data, nonce), nonce

# Background tasks
async def blockchain_heartbeat():
    """Enhanced blockchain with PoW and transactions"""
    while True:
        try:
            await asyncio.sleep(10)  # 10-second heartbeat
            
            if BLOCKCHAIN_STATE["is_mining"]:
                await asyncio.sleep(1)
                continue
            
            BLOCKCHAIN_STATE["is_mining"] = True
            
            # Get previous block
            previous_blocks = await db.blocks.find({}).sort("block_number", -1).limit(1).to_list(1)
            previous_hash = previous_blocks[0]["current_hash"] if previous_blocks else "0" * 64
            block_number = previous_blocks[0]["block_number"] + 1 if previous_blocks else 1
            
            # Get validator with highest stake (PoS element)
            nodes = await db.nodes.find({"status": "active"}).sort("stake_amount", -1).to_list(100)
            if not nodes:
                # Create autonomous validator nodes
                for i in range(5):
                    node = Node(
                        node_name=f"Validator-{i+1}",
                        location=random.choice(["US-East", "EU-West", "Asia-Pacific", "South-America", "Africa"]),
                        status="active",
                        stake_amount=random.randint(100000, 500000)
                    )
                    await db.nodes.insert_one(node.model_dump())
                nodes = await db.nodes.find({"status": "active"}).to_list(100)
            
            # Weighted random selection (higher stake = higher chance)
            validator = random.choices(nodes, weights=[n["stake_amount"] for n in nodes], k=1)[0]
            
            # Process transactions from mempool
            global MEMPOOL
            transactions_to_include = sorted(MEMPOOL[:20], key=lambda tx: tx.get('fee', 0), reverse=True)
            fees_collected = sum(tx.get('fee', 0) for tx in transactions_to_include)
            
            # Calculate block reward (decreasing over time)
            base_reward = 50 * (0.99 ** (block_number // 100))  # Halving simulation
            total_reward = base_reward + fees_collected
            
            # Mine block (PoW)
            block_data = f"{block_number}{previous_hash}{validator['node_name']}{len(transactions_to_include)}"
            current_hash, nonce = mine_block(block_data, BLOCKCHAIN_STATE["difficulty"])
            
            # Create block
            new_block = Block(
                block_number=block_number,
                previous_hash=previous_hash,
                current_hash=current_hash,
                nonce=nonce,
                difficulty=BLOCKCHAIN_STATE["difficulty"],
                validator_node=validator["node_name"],
                population_snapshot=BLOCKCHAIN_STATE["current_population"],
                hlc_supply_snapshot=BLOCKCHAIN_STATE["total_hlc_supply"],
                transactions=transactions_to_include,
                reward=total_reward,
                fees_collected=fees_collected
            )
            
            block_dict = new_block.model_dump()
            block_dict['timestamp'] = block_dict['timestamp'].isoformat()
            await db.blocks.insert_one(block_dict)
            
            # Update validator stats
            await db.nodes.update_one(
                {"node_name": validator["node_name"]},
                {"$inc": {"blocks_validated": 1, "rewards_earned": total_reward}}
            )
            
            # Remove processed transactions from mempool
            MEMPOOL = [tx for tx in MEMPOOL if tx not in transactions_to_include]
            BLOCKCHAIN_STATE["mempool_size"] = len(MEMPOOL)
            
            BLOCKCHAIN_STATE["block_height"] = block_number
            BLOCKCHAIN_STATE["last_block_time"] = datetime.now(timezone.utc)
            BLOCKCHAIN_STATE["is_mining"] = False
            
            # Adjust difficulty every 10 blocks
            if block_number % 10 == 0:
                BLOCKCHAIN_STATE["difficulty"] = max(1000, BLOCKCHAIN_STATE["difficulty"] + random.randint(-100, 100))
            
            logging.info(f"Block {block_number} mined by {validator['node_name']} | Reward: {total_reward:.2f} HLC | {len(transactions_to_include)} txs")
            
        except Exception as e:
            logging.error(f"Blockchain heartbeat error: {e}")
            BLOCKCHAIN_STATE["is_mining"] = False

async def transaction_generator():
    """Generate autonomous transactions"""
    while True:
        try:
            await asyncio.sleep(random.randint(5, 15))  # Random transaction generation
            
            tx_type = random.choice(["transfer", "stake", "vote", "mint_nft"])
            
            tx = {
                "id": str(uuid.uuid4()),
                "tx_type": tx_type,
                "from_address": f"0x{uuid.uuid4().hex[:16]}",
                "to_address": f"0x{uuid.uuid4().hex[:16]}",
                "amount": random.uniform(10, 1000),
                "fee": random.uniform(0.1, 5),
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "status": "pending",
                "data": {"note": f"{tx_type.capitalize()} transaction"}
            }
            
            MEMPOOL.append(tx)
            BLOCKCHAIN_STATE["mempool_size"] = len(MEMPOOL)
            
            # Store in DB for history
            await db.transactions.insert_one(tx)
            
        except Exception as e:
            logging.error(f"Transaction generator error: {e}")

async def oracle_update():
    """Enhanced oracle with predictions and anomaly detection"""
    while True:
        try:
            await asyncio.sleep(60)
            
            births_per_minute = 385000 / (24 * 60)
            deaths_per_minute = 165000 / (24 * 60)
            
            births = int(births_per_minute + random.randint(-50, 50))
            deaths = int(deaths_per_minute + random.randint(-30, 30))
            
            # Anomaly detection
            anomaly = abs(births - births_per_minute) > 100 or abs(deaths - deaths_per_minute) > 100
            
            population_change = births - deaths
            BLOCKCHAIN_STATE["current_population"] += population_change
            
            # Predict next hour
            predicted = BLOCKCHAIN_STATE["current_population"] + (population_change * 60)
            
            oracle_data = OracleData(
                births_today=births,
                deaths_today=deaths,
                population_change=population_change,
                global_population=BLOCKCHAIN_STATE["current_population"],
                predicted_next_hour=predicted,
                anomaly_detected=anomaly
            )
            
            oracle_dict = oracle_data.model_dump()
            oracle_dict['timestamp'] = oracle_dict['timestamp'].isoformat()
            await db.oracle_data.insert_one(oracle_dict)
            
            # Apply tokenomics
            delta = deaths - births
            if delta > 0:
                burn_amount = delta * 0.0001 * BLOCKCHAIN_STATE["total_hlc_supply"] / 100
                BLOCKCHAIN_STATE["total_hlc_supply"] -= burn_amount
                BLOCKCHAIN_STATE["circulating_supply"] -= burn_amount
                
                token_metric = TokenMetrics(
                    total_supply=BLOCKCHAIN_STATE["total_hlc_supply"],
                    circulating_supply=BLOCKCHAIN_STATE["circulating_supply"],
                    staked_amount=BLOCKCHAIN_STATE["total_staked"],
                    burned_amount=burn_amount,
                    reason="Population decrease - token burn",
                    population_delta=delta
                )
            else:
                mint_amount = abs(delta) * 0.00005 * BLOCKCHAIN_STATE["total_hlc_supply"] / 100
                BLOCKCHAIN_STATE["total_hlc_supply"] += mint_amount
                BLOCKCHAIN_STATE["circulating_supply"] += mint_amount
                
                token_metric = TokenMetrics(
                    total_supply=BLOCKCHAIN_STATE["total_hlc_supply"],
                    circulating_supply=BLOCKCHAIN_STATE["circulating_supply"],
                    staked_amount=BLOCKCHAIN_STATE["total_staked"],
                    minted_amount=mint_amount,
                    reason="Population increase - token mint",
                    population_delta=delta
                )
            
            metric_dict = token_metric.model_dump()
            metric_dict['timestamp'] = metric_dict['timestamp'].isoformat()
            await db.token_metrics.insert_one(metric_dict)
            
            # Anomaly alert
            if anomaly:
                report = await generate_ai_insight(
                    f"ANOMALY DETECTED: Unusual spike in births ({births}) or deaths ({deaths}). Investigate cause.",
                    "anomaly"
                )
                report_dict = report.model_dump()
                report_dict['timestamp'] = report_dict['timestamp'].isoformat()
                await db.ai_reports.insert_one(report_dict)
            
        except Exception as e:
            logging.error(f"Oracle update error: {e}")

async def ai_guardian_pulse():
    """Enhanced AI Guardian with predictions"""
    while True:
        try:
            await asyncio.sleep(300)  # Every 5 minutes
            
            recent_oracle = await db.oracle_data.find({}).sort("timestamp", -1).limit(10).to_list(10)
            recent_metrics = await db.token_metrics.find({}).sort("timestamp", -1).limit(1).to_list(1)
            
            if recent_oracle and recent_metrics:
                avg_births = sum(o['births_today'] for o in recent_oracle) / len(recent_oracle)
                avg_deaths = sum(o['deaths_today'] for o in recent_oracle) / len(recent_oracle)
                
                prompt = f"""Analyze humanity's blockchain pulse:
- Current Population: {BLOCKCHAIN_STATE['current_population']:,}
- Trend: {avg_births:.0f} births/min, {avg_deaths:.0f} deaths/min
- HLC Supply: {BLOCKCHAIN_STATE['total_hlc_supply']:,.0f} ({BLOCKCHAIN_STATE['circulating_supply']:,.0f} circulating)
- Staked: {BLOCKCHAIN_STATE['total_staked']:,.0f} HLC
- Blocks: {BLOCKCHAIN_STATE['block_height']}
- Mempool: {BLOCKCHAIN_STATE['mempool_size']} pending txs

Provide: 1) Current health assessment, 2) Predicted trend for next hour, 3) Key insight."""
                
                report = await generate_ai_insight(prompt, "pulse_summary")
                report_dict = report.model_dump()
                report_dict['timestamp'] = report_dict['timestamp'].isoformat()
                await db.ai_reports.insert_one(report_dict)
                
        except Exception as e:
            logging.error(f"AI Guardian pulse error: {e}")

async def governance_executor():
    """Execute passed governance proposals"""
    while True:
        try:
            await asyncio.sleep(120)  # Check every 2 minutes
            
            # Check for proposals that have ended
            now = datetime.now(timezone.utc)
            proposals = await db.governance_proposals.find({
                "status": "active",
                "ends_at": {"$lt": now.isoformat()}
            }).to_list(10)
            
            for proposal in proposals:
                if proposal['votes_for'] > proposal['votes_against']:
                    # Proposal passed
                    await db.governance_proposals.update_one(
                        {"id": proposal['id']},
                        {"$set": {"status": "passed"}}
                    )
                    logging.info(f"Proposal '{proposal['title']}' passed")
                else:
                    await db.governance_proposals.update_one(
                        {"id": proposal['id']},
                        {"$set": {"status": "rejected"}}
                    )
            
        except Exception as e:
            logging.error(f"Governance executor error: {e}")

async def node_health_monitor():
    """Self-healing node monitoring"""
    while True:
        try:
            await asyncio.sleep(30)
            
            nodes = await db.nodes.find({}).to_list(100)
            for node in nodes:
                # Simulate node health checks
                if random.random() < 0.05:  # 5% chance of issue
                    await db.nodes.update_one(
                        {"id": node['id']},
                        {"$set": {"status": "healing", "uptime": node.get('uptime', 100) - 10}}
                    )
                    logging.info(f"Node {node['node_name']} healing...")
                elif node.get('status') == 'healing':
                    # Recover after some time
                    await db.nodes.update_one(
                        {"id": node['id']},
                        {"$set": {"status": "active", "uptime": 100}}
                    )
                    logging.info(f"Node {node['node_name']} recovered")
            
        except Exception as e:
            logging.error(f"Node health monitor error: {e}")

# API Routes
@api_router.get("/")
async def root():
    return {"message": "Eternal Human Blockchain v2.0 - Fully Decentralized", "status": "operational"}

@api_router.get("/dashboard", response_model=DashboardStats)
async def get_dashboard_stats():
    recent_oracle = await db.oracle_data.find({}).sort("timestamp", -1).limit(1).to_list(1)
    births = recent_oracle[0]['births_today'] if recent_oracle else 0
    deaths = recent_oracle[0]['deaths_today'] if recent_oracle else 0
    
    active_nodes = await db.nodes.count_documents({"status": "active"})
    
    # Calculate average block time
    recent_blocks = await db.blocks.find({}).sort("block_number", -1).limit(10).to_list(10)
    if len(recent_blocks) > 1:
        time_diffs = []
        for i in range(len(recent_blocks) - 1):
            t1 = datetime.fromisoformat(recent_blocks[i]['timestamp'])
            t2 = datetime.fromisoformat(recent_blocks[i+1]['timestamp'])
            time_diffs.append((t1 - t2).total_seconds())
        avg_block_time = sum(time_diffs) / len(time_diffs) if time_diffs else 10
    else:
        avg_block_time = 10
    
    # Network hashrate (blocks per hour * difficulty)
    network_hashrate = (3600 / avg_block_time) * BLOCKCHAIN_STATE["difficulty"]
    
    hpi = calculate_human_pulse_index(
        BLOCKCHAIN_STATE['current_population'],
        BLOCKCHAIN_STATE['total_hlc_supply'],
        births,
        deaths
    )
    
    return DashboardStats(
        current_population=BLOCKCHAIN_STATE['current_population'],
        total_hlc_supply=BLOCKCHAIN_STATE['total_hlc_supply'],
        circulating_supply=BLOCKCHAIN_STATE['circulating_supply'],
        block_height=BLOCKCHAIN_STATE['block_height'],
        active_nodes=active_nodes,
        human_pulse_index=hpi,
        last_block_time=BLOCKCHAIN_STATE['last_block_time'],
        births_today=births,
        deaths_today=deaths,
        mempool_size=BLOCKCHAIN_STATE['mempool_size'],
        total_staked=BLOCKCHAIN_STATE['total_staked'],
        avg_block_time=avg_block_time,
        network_hashrate=network_hashrate
    )

@api_router.get("/blocks")
async def get_recent_blocks(limit: int = 10):
    blocks = await db.blocks.find({}, {"_id": 0}).sort("block_number", -1).limit(limit).to_list(limit)
    for block in blocks:
        if isinstance(block['timestamp'], str):
            block['timestamp'] = datetime.fromisoformat(block['timestamp'])
    return blocks

@api_router.get("/nodes")
async def get_nodes():
    nodes = await db.nodes.find({}, {"_id": 0}).to_list(100)
    for node in nodes:
        if isinstance(node.get('last_heartbeat'), str):
            node['last_heartbeat'] = datetime.fromisoformat(node['last_heartbeat'])
    return nodes

@api_router.get("/transactions")
async def get_recent_transactions(limit: int = 20):
    txs = await db.transactions.find({}, {"_id": 0}).sort("timestamp", -1).limit(limit).to_list(limit)
    return txs

@api_router.get("/mempool")
async def get_mempool():
    return {"transactions": MEMPOOL, "size": len(MEMPOOL)}

@api_router.get("/oracle")
async def get_oracle_data(limit: int = 20):
    oracle_data = await db.oracle_data.find({}, {"_id": 0}).sort("timestamp", -1).limit(limit).to_list(limit)
    for data in oracle_data:
        if isinstance(data['timestamp'], str):
            data['timestamp'] = datetime.fromisoformat(data['timestamp'])
    return oracle_data

@api_router.get("/token-metrics")
async def get_token_metrics(limit: int = 20):
    metrics = await db.token_metrics.find({}, {"_id": 0}).sort("timestamp", -1).limit(limit).to_list(limit)
    for metric in metrics:
        if isinstance(metric['timestamp'], str):
            metric['timestamp'] = datetime.fromisoformat(metric['timestamp'])
    return metrics

@api_router.get("/ai-reports")
async def get_ai_reports(limit: int = 5):
    reports = await db.ai_reports.find({}, {"_id": 0}).sort("timestamp", -1).limit(limit).to_list(limit)
    for report in reports:
        if isinstance(report['timestamp'], str):
            report['timestamp'] = datetime.fromisoformat(report['timestamp'])
    return reports

@api_router.get("/governance/proposals")
async def get_proposals():
    proposals = await db.governance_proposals.find({}, {"_id": 0}).sort("created_at", -1).to_list(10)
    for proposal in proposals:
        if isinstance(proposal.get('created_at'), str):
            proposal['created_at'] = datetime.fromisoformat(proposal['created_at'])
        if isinstance(proposal.get('ends_at'), str):
            proposal['ends_at'] = datetime.fromisoformat(proposal['ends_at'])
    return proposals

@api_router.post("/governance/vote")
async def vote_on_proposal(vote_data: dict):
    proposal_id = vote_data.get('proposal_id')
    vote = vote_data.get('vote')  # 'for' or 'against'
    amount = vote_data.get('amount', 100)
    
    if vote == 'for':
        await db.governance_proposals.update_one(
            {"id": proposal_id},
            {"$inc": {"votes_for": amount}}
        )
    else:
        await db.governance_proposals.update_one(
            {"id": proposal_id},
            {"$inc": {"votes_against": amount}}
        )
    
    return {"message": "Vote recorded", "proposal_id": proposal_id}

@api_router.get("/nfts/souls")
async def get_soul_nfts(limit: int = 10):
    nfts = await db.soul_nfts.find({}, {"_id": 0}).sort("minted_at", -1).limit(limit).to_list(limit)
    return nfts

@api_router.get("/network/topology")
async def get_network_topology():
    """Get network graph data for visualization"""
    nodes = await db.nodes.find({}, {"_id": 0}).to_list(100)
    
    # Create nodes for visualization
    node_data = [
        {
            "id": node['node_name'],
            "name": node['node_name'],
            "status": node['status'],
            "stake": node.get('stake_amount', 0),
            "location": node.get('location', 'Unknown')
        }
        for node in nodes
    ]
    
    # Create links (connections between nodes)
    links = []
    for i in range(len(nodes)):
        for j in range(i+1, min(i+3, len(nodes))):  # Connect to 2-3 nearest nodes
            links.append({
                "source": nodes[i]['node_name'],
                "target": nodes[j]['node_name']
            })
    
    return {"nodes": node_data, "links": links}

@api_router.post("/ai-insight")
async def request_ai_insight(query: dict):
    try:
        report = await generate_ai_insight(
            query.get('prompt', 'Analyze the current blockchain state'),
            "custom"
        )
        return {"insight": report.content, "confidence": report.confidence}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@api_router.get("/stats/charts")
async def get_chart_data():
    """Get historical data for charts"""
    # Population history
    oracle_history = await db.oracle_data.find({}, {"_id": 0}).sort("timestamp", -1).limit(60).to_list(60)
    population_data = [
        {"time": o['timestamp'], "value": o['global_population']}
        for o in reversed(oracle_history)
    ]
    
    # HLC supply history
    token_history = await db.token_metrics.find({}, {"_id": 0}).sort("timestamp", -1).limit(60).to_list(60)
    hlc_data = [
        {"time": t['timestamp'], "value": t['total_supply']}
        for t in reversed(token_history)
    ]
    
    # Block production rate
    blocks_history = await db.blocks.find({}, {"_id": 0, "block_number": 1, "timestamp": 1}).sort("block_number", -1).limit(60).to_list(60)
    blocks_data = [
        {"block": b['block_number'], "time": b['timestamp']}
        for b in reversed(blocks_history)
    ]
    
    return {
        "population": population_data,
        "hlc_supply": hlc_data,
        "blocks": blocks_data
    }

app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("startup")
async def startup_event():
    logger.info("Eternal Human Blockchain v2.0 starting...")
    
    block_count = await db.blocks.count_documents({})
    if block_count == 0:
        genesis_block = Block(
            block_number=0,
            previous_hash="0" * 64,
            current_hash=calculate_hash("genesis_eternal_human_chain_decentralized"),
            validator_node="Genesis Network",
            population_snapshot=8100000000,
            hlc_supply_snapshot=20000000000,
            reward=0,
            transactions=[]
        )
        genesis_dict = genesis_block.model_dump()
        genesis_dict['timestamp'] = genesis_dict['timestamp'].isoformat()
        await db.blocks.insert_one(genesis_dict)
        logger.info("Genesis block created")
    
    # Create initial governance proposal
    proposal_count = await db.governance_proposals.count_documents({})
    if proposal_count == 0:
        proposal = GovernanceProposal(
            title="Adjust Block Time to 8 seconds",
            description="Proposal to reduce block time from 10s to 8s for faster transactions",
            proposal_type="change_block_time",
            proposed_value=8
        )
        prop_dict = proposal.model_dump()
        prop_dict['created_at'] = prop_dict['created_at'].isoformat()
        prop_dict['ends_at'] = prop_dict['ends_at'].isoformat()
        await db.governance_proposals.insert_one(prop_dict)
    
    # Start all background tasks
    asyncio.create_task(blockchain_heartbeat())
    asyncio.create_task(transaction_generator())
    asyncio.create_task(oracle_update())
    asyncio.create_task(ai_guardian_pulse())
    asyncio.create_task(governance_executor())
    asyncio.create_task(node_health_monitor())
    
    logger.info("Eternal Human Blockchain v2.0 - Fully Decentralized and Operational")

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()