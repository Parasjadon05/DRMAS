# Demo Curl Commands for DRMAS - Copy & Paste Ready

**Production URL:** `https://drmas-334451141424.us-central1.run.app`

---

## 1. Health Check

```bash
curl -X GET "https://drmas-334451141424.us-central1.run.app/health"
```

**Pretty Print:**
```bash
curl -X GET "https://drmas-334451141424.us-central1.run.app/health" | python -m json.tool
```

---

## 2. System Information

```bash
curl -X GET "https://drmas-334451141424.us-central1.run.app/"
```

**Pretty Print:**
```bash
curl -X GET "https://drmas-334451141424.us-central1.run.app/" | python -m json.tool
```

---

## 3. List All Agents

```bash
curl -X GET "https://drmas-334451141424.us-central1.run.app/agents"
```

**Pretty Print:**
```bash
curl -X GET "https://drmas-334451141424.us-central1.run.app/agents" | python -m json.tool
```

---

## 4. Monitor Location (MAIN DEMO)

### San Francisco (Default Demo Location)

```bash
curl -X POST "https://drmas-334451141424.us-central1.run.app/monitor" -H "Content-Type: application/json" -d '{"latitude":37.7749,"longitude":-122.4194,"location_name":"San Francisco"}'
```

**Pretty Print:**
```bash
curl -X POST "https://drmas-334451141424.us-central1.run.app/monitor" -H "Content-Type: application/json" -d '{"latitude":37.7749,"longitude":-122.4194,"location_name":"San Francisco"}' | python -m json.tool
```

### New York City

```bash
curl -X POST "https://drmas-334451141424.us-central1.run.app/monitor" -H "Content-Type: application/json" -d '{"latitude":40.7128,"longitude":-74.0060,"location_name":"New York City"}'
```

### Los Angeles

```bash
curl -X POST "https://drmas-334451141424.us-central1.run.app/monitor" -H "Content-Type: application/json" -d '{"latitude":34.0522,"longitude":-118.2437,"location_name":"Los Angeles"}'
```

### London

```bash
curl -X POST "https://drmas-334451141424.us-central1.run.app/monitor" -H "Content-Type: application/json" -d '{"latitude":51.5074,"longitude":-0.1278,"location_name":"London"}'
```

### Tokyo

```bash
curl -X POST "https://drmas-334451141424.us-central1.run.app/monitor" -H "Content-Type: application/json" -d '{"latitude":35.6762,"longitude":139.6503,"location_name":"Tokyo"}'
```

### Without Location Name (Just Coordinates)

```bash
curl -X POST "https://drmas-334451141424.us-central1.run.app/monitor" -H "Content-Type: application/json" -d '{"latitude":37.7749,"longitude":-122.4194}'
```

---

## 5. Get System Metrics

```bash
curl -X GET "https://drmas-334451141424.us-central1.run.app/metrics"
```

**Pretty Print:**
```bash
curl -X GET "https://drmas-334451141424.us-central1.run.app/metrics" | python -m json.tool
```

---

## 6. API Documentation

```bash
curl -X GET "https://drmas-334451141424.us-central1.run.app/api-docs"
```

**Pretty Print:**
```bash
curl -X GET "https://drmas-334451141424.us-central1.run.app/api-docs" | python -m json.tool
```

---

## Complete Demo Sequence

Run these commands in order for a complete demonstration:

```bash
# 1. Check system health
echo "=== 1. Health Check ==="
curl -X GET "https://drmas-334451141424.us-central1.run.app/health" | python -m json.tool
echo ""

# 2. Get system info
echo "=== 2. System Information ==="
curl -X GET "https://drmas-334451141424.us-central1.run.app/" | python -m json.tool
echo ""

# 3. List all agents
echo "=== 3. List All Agents ==="
curl -X GET "https://drmas-334451141424.us-central1.run.app/agents" | python -m json.tool
echo ""

# 4. Monitor San Francisco (Main Demo)
echo "=== 4. Monitor San Francisco (Main Demo) ==="
curl -X POST "https://drmas-334451141424.us-central1.run.app/monitor" -H "Content-Type: application/json" -d '{"latitude":37.7749,"longitude":-122.4194,"location_name":"San Francisco"}' | python -m json.tool
echo ""

# 5. Get metrics after monitoring
echo "=== 5. System Metrics ==="
curl -X GET "https://drmas-334451141424.us-central1.run.app/metrics" | python -m json.tool
```

---

## One-Liner Demo Commands

### Quick Health Check
```bash
curl -s "https://drmas-334451141424.us-central1.run.app/health" | python -m json.tool
```

### Quick Monitor (San Francisco)
```bash
curl -s -X POST "https://drmas-334451141424.us-central1.run.app/monitor" -H "Content-Type: application/json" -d '{"latitude":37.7749,"longitude":-122.4194,"location_name":"San Francisco"}' | python -m json.tool
```

### Quick Agent List
```bash
curl -s "https://drmas-334451141424.us-central1.run.app/agents" | python -m json.tool
```

---

## Demo Script (Save as demo.sh)

Create a file `demo.sh` with this content:

```bash
#!/bin/bash

# DRMAS Demo Script
echo "╔═══════════════════════════════════════════════════════╗"
echo "║   Disaster Response Multi-Agent System (DRMAS)       ║"
echo "║   Demo Script                                        ║"
echo "╚═══════════════════════════════════════════════════════╝"
echo ""

# Function to print section header
print_section() {
    echo ""
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo "  $1"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo ""
}

# 1. Health Check
print_section "1. Health Check"
curl -s -X GET "https://drmas-334451141424.us-central1.run.app/health" | python -m json.tool

# 2. System Info
print_section "2. System Information"
curl -s -X GET "https://drmas-334451141424.us-central1.run.app/" | python -m json.tool

# 3. List Agents
print_section "3. List All Agents (13 Agents)"
curl -s -X GET "https://drmas-334451141424.us-central1.run.app/agents" | python -m json.tool

# 4. Main Demo - Monitor San Francisco
print_section "4. Monitor San Francisco (Main Demo)"
echo "Monitoring location: San Francisco (37.7749, -122.4194)"
echo "This will trigger all 13 agents..."
echo ""
START_TIME=$(date +%s)
curl -s -X POST "https://drmas-334451141424.us-central1.run.app/monitor" -H "Content-Type: application/json" -d '{"latitude":37.7749,"longitude":-122.4194,"location_name":"San Francisco"}' | python -m json.tool
END_TIME=$(date +%s)
ELAPSED=$((END_TIME - START_TIME))
echo ""
echo "⏱️  Response time: ${ELAPSED} seconds"

# 5. Metrics
print_section "5. System Metrics"
curl -s -X GET "https://drmas-334451141424.us-central1.run.app/metrics" | python -m json.tool

echo ""
echo "╔═══════════════════════════════════════════════════════╗"
echo "║   Demo Complete!                                     ║"
echo "╚═══════════════════════════════════════════════════════╝"
```

**Make it executable:**
```bash
chmod +x demo.sh
```

**Run it:**
```bash
./demo.sh
```

---

## Video Demo Commands

### For Recording Video Demo

**Command 1: Health Check (Quick)**
```bash
curl -X GET "https://drmas-334451141424.us-central1.run.app/health"
```

**Command 2: Main Demo (San Francisco)**
```bash
curl -X POST "https://drmas-334451141424.us-central1.run.app/monitor" -H "Content-Type: application/json" -d '{"latitude":37.7749,"longitude":-122.4194,"location_name":"San Francisco"}'
```

**Command 3: Show Results (Pretty)**
```bash
curl -s -X POST "https://drmas-334451141424.us-central1.run.app/monitor" -H "Content-Type: application/json" -d '{"latitude":37.7749,"longitude":-122.4194,"location_name":"San Francisco"}' | python -m json.tool
```

---

## Testing Different Scenarios

### High Fire Risk Area (Hot, Dry Location)
```bash
curl -X POST "https://drmas-334451141424.us-central1.run.app/monitor" -H "Content-Type: application/json" -d '{"latitude":34.0522,"longitude":-118.2437,"location_name":"Los Angeles (Fire Risk Test)"}'
```

### Coastal Area (Flood Risk Test)
```bash
curl -X POST "https://drmas-334451141424.us-central1.run.app/monitor" -H "Content-Type: application/json" -d '{"latitude":25.7617,"longitude":-80.1918,"location_name":"Miami (Flood Risk Test)"}'
```

### Urban Area (Air Quality Test)
```bash
curl -X POST "https://drmas-334451141424.us-central1.run.app/monitor" -H "Content-Type: application/json" -d '{"latitude":40.7128,"longitude":-74.0060,"location_name":"New York City (Air Quality Test)"}'
```

---

## Troubleshooting

### Check if API is accessible
```bash
curl -I "https://drmas-334451141424.us-central1.run.app/health"
```

### Check response time
```bash
time curl -X POST "https://drmas-334451141424.us-central1.run.app/monitor" -H "Content-Type: application/json" -d '{"latitude":37.7749,"longitude":-122.4194,"location_name":"San Francisco"}'
```

### Verbose output (see headers)
```bash
curl -v -X GET "https://drmas-334451141424.us-central1.run.app/health"
```

### Save response to file
```bash
curl -X POST "https://drmas-334451141424.us-central1.run.app/monitor" -H "Content-Type: application/json" -d '{"latitude":37.7749,"longitude":-122.4194,"location_name":"San Francisco"}' -o response.json
```

---

## Expected Response Format

The `/monitor` endpoint returns:

```json
{
  "status": "success",
  "result": {
    "location": {
      "latitude": 37.7749,
      "longitude": -122.4194,
      "name": "San Francisco"
    },
    "risk_assessments": {
      "fire": {
        "risk_level": "low",
        "risk_score": 0.0
      },
      "flood": {
        "risk_level": "low",
        "risk_score": 0.0
      },
      "air_quality": {
        "level": "moderate",
        "current_aqi": 63,
        "pollutants": {
          "pm25": 63,
          "pm10": 0,
          "o3": 8.8
        }
      }
    },
    "health_advisories": {
      "disaster_type": "air_quality",
      "risk_level": "low",
      "advisories": []
    },
    "nearby_resources": {
      "hospital": 10,
      "shelter": 6,
      "evacuation_center": 3
    },
    "overall_risk_level": "low",
    "primary_disaster": null,
    "session_id": "..."
  },
  "session_id": "..."
}
```

---

## Notes for Video Demo

1. **Use San Francisco** as the default location (matches script)
2. **Show the curl command** first, then execute it
3. **Wait for response** (10-16 seconds)
4. **Highlight key results:**
   - Risk assessments
   - Number of hospitals/shelters found
   - Response time
5. **Use pretty print** (`python -m json.tool`) for readable output
6. **Show timing** - mention "12 seconds" as shown in script

---

## Quick Reference Card

```bash
# Health Check
curl "https://drmas-334451141424.us-central1.run.app/health"

# System Info
curl "https://drmas-334451141424.us-central1.run.app/"

# List Agents
curl "https://drmas-334451141424.us-central1.run.app/agents"

# Monitor (Main Demo)
curl -X POST "https://drmas-334451141424.us-central1.run.app/monitor" -H "Content-Type: application/json" -d '{"latitude":37.7749,"longitude":-122.4194,"location_name":"San Francisco"}'

# Metrics
curl "https://drmas-334451141424.us-central1.run.app/metrics"
```

---

## 🎬 MAIN DEMO COMMAND (For Video)

**Copy this command for your video demo:**
```bash
curl -X POST "https://drmas-334451141424.us-central1.run.app/monitor" -H "Content-Type: application/json" -d '{"latitude":37.7749,"longitude":-122.4194,"location_name":"San Francisco"}'
```

**Pretty print version:**
```bash
curl -s -X POST "https://drmas-334451141424.us-central1.run.app/monitor" -H "Content-Type: application/json" -d '{"latitude":37.7749,"longitude":-122.4194,"location_name":"San Francisco"}' | python -m json.tool
```

---

**Production URL:** `https://drmas-334451141424.us-central1.run.app`
**Local URL:** `http://localhost:8080` (when running locally)

