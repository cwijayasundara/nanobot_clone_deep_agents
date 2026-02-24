---
name: weather
description: "Fetch current weather information for a location"
always: false
---

# Weather Skill

When the user asks about weather, use the `execute` tool to fetch weather data.

## Usage

```bash
curl -s "wttr.in/{location}?format=j1"
```

Replace `{location}` with the city name (URL-encoded if it contains spaces).

## Response Format

Parse the JSON response to extract:
- Current temperature and "feels like" temperature
- Weather description (e.g., "Partly cloudy")
- Wind speed and direction
- Humidity
- Visibility

## Example

For "What's the weather in London?":
```bash
curl -s "wttr.in/London?format=j1"
```

Present the information in a concise, readable format.
