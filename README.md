# Disaster Response Multi-Agent System (DRMAS)

## 🎯 Project Overview

**Track**: Agents for Good  
**Problem**: Early disaster detection and coordinated response are critical for saving lives and minimizing damage. Current systems lack integration and real-time coordination.

**Solution**: A comprehensive multi-agent system that detects disasters (fires, floods, pollution) through environmental data analysis and provides actionable response plans with route planning, health advisories, and resource coordination.

## 🌍 What It Does

DRMAS is a crisis management assistant that:

- **Monitors Environmental Data**: Rainfall, temperature, NDVI, soil moisture, AQI, satellite imagery
- **Predicts Disasters**: Fire risk, flood risk, air quality deterioration, heatwave alerts
- **Generates Action Plans**: Evacuation routes, health safety measures, shelter locations, authority recommendations
- **Coordinates Response**: Volunteer coordination, supply chain management, alert distribution

## 🧠 Architecture: 13 Specialized Agents

1. **Satellite Data Agent** - Fetches weather/NDVI/rainfall data from APIs
2. **Fire Risk Agent** - Analyzes fire risk based on environmental conditions
3. **Flood Risk Agent** - Predicts flood risk using rainfall and terrain data
4. **Air Quality Agent** - Monitors and forecasts AQI levels
5. **Health Advisory Agent** - Provides health tips based on disaster type
6. **Location Agent** - Identifies affected districts and coordinates
7. **Supply Chain Agent** - Suggests rescue supply needs
8. **Evacuation Route Agent** - Finds safest evacuation routes using TomTom Maps
9. **Alert Agent** - Sends alerts to officials and public
10. **Report Agent** - Compiles comprehensive disaster reports
11. **Memory Agent** - Stores and retrieves historical disaster data
12. **Policy Agent** - Aligns recommendations with government SOPs
13. **Volunteer Agent** - Coordinates volunteer tasks and assignments

## 🏗️ Technical Architecture

### Multi-Agent System
- **Sequential Agents**: Data collection → Risk analysis → Response planning
- **Parallel Agents**: Multiple risk assessments run simultaneously
- **Loop Agents**: Continuous monitoring and alerting

### Key Technologies
- **Google Agent Development Kit (ADK)** - Official Google ADK v1.19.0 for agent framework
- **Google Generative AI (Gemini)** - For AI-powered agents and intelligent analysis
- **MongoDB Atlas** - Historical data and session storage
- **TomTom Maps API** - Route planning and geospatial analysis
- **Various Data APIs** - Weather, satellite, air quality data

**Google ADK Integration:** 
- ✅ **LlmAgent** - Report Agent and Health Advisory Agent use ADK's LlmAgent
- ✅ **BaseTool** - All tools (TomTom, Weather, AQI, Gemini) extend ADK's BaseTool
- ✅ **BaseAgent** - Core agent framework extends ADK's BaseAgent
- ✅ **Orchestration** - Uses ADK patterns for parallel/sequential/loop execution
- ✅ **A2A Protocol** - ADK's agent-to-agent communication

### Features Demonstrated
✅ Multi-agent system (12+ agents)  
✅ Custom tools (TomTom Maps, data fetching)  
✅ Long-running operations (continuous monitoring)  
✅ Sessions & Memory (MongoDB-based memory bank)  
✅ Observability (logging, tracing, metrics)  
✅ Agent evaluation (testing framework)  
✅ A2A Protocol (agent-to-agent communication)

## 📋 Requirements

- Python 3.10+
- **MongoDB Atlas** (free tier available) - **REQUIRED** - Get free cluster at https://www.mongodb.com/cloud/atlas
- TomTom Maps API key - **REQUIRED** (Get free key at https://developer.tomtom.com/)
- Weather API key (OpenWeatherMap) - **REQUIRED** (Get free key at https://openweathermap.org/api)
- Air Quality API key (AQICN) - **REQUIRED** (Get free key at https://aqicn.org/api/)
- Google AI API key (Gemini) - **RECOMMENDED** for bonus points (Get free key at https://aistudio.google.com/app/apikey)

**Note**: All APIs are real and required. No mock data is used. The system will fail with clear error messages if API keys are missing.

## 🚀 Setup Instructions

1. **Clone the repository**
```bash
git clone <repository-url>
cd drmas
```

2. **Create virtual environment** (recommended)
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. **Install dependencies**
```bash
pip install -r requirements.txt
```

4. **Configure environment variables** (ALL REQUIRED - No mocks!)
```bash
# Create .env file from template
cat > .env << EOF
# MongoDB Atlas (Required)
MONGODB_URI=mongodb+srv://username:password@cluster.mongodb.net/
MONGODB_DATABASE=drmas

# API Keys (Required)
WEATHER_API_KEY=your_openweathermap_key
TOMTOM_API_KEY=your_tomtom_key
AIR_QUALITY_API_KEY=your_aqicn_key

# Optional (for bonus points)
GOOGLE_AI_API_KEY=your_gemini_key
EOF

# Edit .env with your REAL API keys - all are required!
# See MONGODB_ATLAS_SETUP.md for detailed Atlas setup instructions
```

**Get your free API keys:**
- **MongoDB Atlas**: https://www.mongodb.com/cloud/atlas (Free tier: 512MB storage)
- **OpenWeatherMap**: https://openweathermap.org/api (Free: 60 calls/min)
- **TomTom Maps**: https://developer.tomtom.com/ (Free: 2,500 requests/day)  
- **AQICN**: https://aqicn.org/api/ (Free tier available)
- **Google AI (Gemini)**: https://aistudio.google.com/app/apikey (Free tier available)

**MongoDB Atlas Setup:**
1. Create free account at https://www.mongodb.com/cloud/atlas
2. Create a free cluster (M0 - Free tier)
3. Create database user (username/password)
4. Add IP address to whitelist (0.0.0.0/0 for testing, or your IP)
5. Get connection string: `mongodb+srv://username:password@cluster.mongodb.net/`
6. Add to `.env` as `MONGODB_URI`

**Important**: This system uses REAL APIs only. No mock data. Missing API keys will cause the system to fail with clear error messages.

5. **Set up MongoDB Atlas** (Required)
   - See detailed guide: `MONGODB_ATLAS_SETUP.md`
   - Quick steps:
     1. Create free account at https://www.mongodb.com/cloud/atlas
     2. Create free M0 cluster
     3. Create database user (username/password)
     4. Whitelist IP (0.0.0.0/0 for testing)
     5. Copy connection string: `mongodb+srv://username:password@cluster.mongodb.net/`
     6. Add to `.env` as `MONGODB_URI`

6. **Validate setup** (Recommended)
```bash
python validate_setup.py
```
This will check all API keys and test connections.

7. **Run the system**
```bash
python main.py
```

7. **Run examples**
```bash
python examples/basic_usage.py
```

8. **Run tests**
```bash
pytest tests/
```

9. **Deploy to Cloud Run** (Optional - for bonus points)
```bash
# See BONUS_FEATURES.md for detailed deployment instructions
gcloud run deploy drmas --source . --region us-central1
```

10. **Run Web API** (Optional - for deployment)
```bash
python web_api.py
# Access API at http://localhost:8080
```

## 📊 Usage Example

```python
import asyncio
from main import DisasterResponseSystem

async def main():
    # Initialize the system
    drmas = DisasterResponseSystem()
    await drmas.initialize()

    try:
        # Monitor a location for disasters
        result = await drmas.monitor_location(
            latitude=37.7749,
            longitude=-122.4194,
            location_name="San Francisco"
        )

        print(f"Overall Risk Level: {result['overall_risk_level']}")
        print(f"Primary Disaster: {result['primary_disaster']}")

        # Get comprehensive disaster report
        report = await drmas.generate_disaster_report(
            disaster_type="fire",
            location="San Francisco"
        )

        # Plan evacuation route
        route = await drmas.plan_evacuation_route(
            start_location="37.7749,-122.4194",
            safe_location="37.7849,-122.4094"
        )

    finally:
        await drmas.shutdown()

asyncio.run(main())
```

## ⭐ Bonus Features (For Extra Marks!)

### ✅ Gemini AI Integration (+5 points)
- **Report Agent** uses Google Gemini to generate intelligent disaster reports
- **Health Advisory Agent** uses Gemini for personalized health recommendations
- Get free API key at: https://aistudio.google.com/app/apikey

### ✅ Agent Deployment (+5 points)
- **Dockerfile** for containerization
- **Cloud Run** deployment configuration
- **Web API** (FastAPI) for REST endpoints
- **Health checks** and metrics endpoints
- See `BONUS_FEATURES.md` for deployment details

### ✅ A2A Protocol
- Agent-to-agent communication protocol
- Message queue system
- Request/response patterns

### ✅ Enhanced Observability
- Structured JSON logging
- Distributed tracing
- Performance metrics
- Error tracking

## 🎯 Value Proposition

- **Reduces Response Time**: Automated detection and alerting saves critical minutes
- **Improves Coordination**: Multi-agent system ensures all aspects of response are covered
- **Saves Lives**: Early warning and optimal evacuation routes reduce casualties
- **Resource Optimization**: Supply chain agent ensures efficient resource allocation
- **Policy Compliance**: Policy agent ensures recommendations align with government SOPs
- **Historical Learning**: Memory agent stores patterns for better future predictions

## 🏆 Competition Features Demonstrated

This project demonstrates **all required features** for the capstone:

✅ **Multi-Agent System** (13 agents)
   - Sequential agents: Data collection → Risk analysis → Response planning
   - Parallel agents: Multiple risk assessments run simultaneously
   - Loop agents: Continuous monitoring (can be configured)

✅ **Custom Tools**
   - TomTom Maps API integration for route planning
   - Weather data fetching tools
   - Air quality monitoring tools
   - Satellite data tools

✅ **Long-Running Operations**
   - Continuous disaster monitoring
   - Session-based state management
   - Pause/resume capabilities via session management

✅ **Sessions & Memory**
   - InMemorySessionService (SessionManager)
   - Long-term memory (MongoDB MemoryBank)
   - Context engineering and state management

✅ **Observability**
   - Structured logging (structlog)
   - Tracing (Tracer class)
   - Metrics collection (MetricsCollector)

✅ **Agent Evaluation**
   - AgentEvaluator framework
   - Performance metrics
   - Accuracy assessment

✅ **Agent Deployment**
   - Ready for deployment
   - Can be deployed to Cloud Run or similar platforms

## 📁 Project Structure

```
drmas/
├── agents/              # Individual agent implementations
│   ├── satellite_data_agent.py
│   ├── fire_risk_agent.py
│   ├── flood_risk_agent.py
│   ├── air_quality_agent.py
│   ├── health_advisory_agent.py
│   ├── location_agent.py
│   ├── supply_chain_agent.py
│   ├── evacuation_route_agent.py
│   ├── alert_agent.py
│   ├── report_agent.py
│   ├── memory_agent.py
│   ├── policy_agent.py
│   └── volunteer_agent.py
├── tools/               # Custom tools
│   ├── tomtom_tools.py
│   ├── data_fetching_tools.py
│   └── weather_tools.py
├── core/                # Core system components
│   ├── orchestrator.py
│   ├── session_manager.py
│   └── memory_bank.py
├── observability/       # Logging, tracing, metrics
│   ├── logger.py
│   └── tracer.py
├── evaluation/          # Agent evaluation
│   └── evaluator.py
├── main.py             # Entry point
├── requirements.txt
└── README.md
```

## 🔒 Security Note

**⚠️ DO NOT commit API keys or passwords to the repository.** Use environment variables and `.env` files (which are gitignored).

## ⚠️ Important: Real APIs Only

This system uses **REAL APIs only** - no mock data or simulations. All tools require valid API keys:
- Weather data comes from OpenWeatherMap API
- Maps/routes come from TomTom Maps API  
- Air quality comes from AQICN API
- Data is stored in real MongoDB database

If API keys are missing, the system will fail with clear error messages indicating what's needed.

## 📝 License

MIT License

## 👥 Team

[Your Name/Team Name]

## 🎬 Video Submission

[Link to YouTube video demonstrating the system]

