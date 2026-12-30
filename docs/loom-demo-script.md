# Loom Recording Script

## Recording Setup

**Duration:** 2-3 minutes maximum  
**Tool:** Loom screen recorder (https://www.loom.com)  
**Screen:** Full screen or VS Code window  

## Preparation Checklist

Before recording:
- [ ] Project open in VS Code
- [ ] Terminal ready with virtual environment activated
- [ ] `.env` configured with valid API keys
- [ ] Browser window closed (will launch during demo)
- [ ] Practice run completed
- [ ] Timer visible (aim for <3 minutes)

## Script

### 0:00-0:20 — Introduction (20 seconds)

**Show:** GitHub repository or project README

**Say:**  
"Hi, I'm [Your Name]. This is my submission for the SoftwareBrio AI Engineer internship. I built an autonomous lead enrichment agent that extracts structured company intelligence from websites using web crawling, LLM analysis, and external search integration."

### 0:20-0:55 — Architecture Overview (35 seconds)

**Show:** Project structure in VS Code (src/lead_enrichment/)

**Say:**  
"The system uses Playwright for browser automation, BeautifulSoup and Trafilatura for content extraction, OpenAI for structured intelligence extraction, and Tavily for LinkedIn discovery."

**Navigate through:**
- `src/lead_enrichment/crawler/` — "Web crawling with JavaScript support"
- `src/lead_enrichment/llm/` — "LLM-powered extraction with Pydantic validation"
- `src/lead_enrichment/agent/` — "Autonomous research workflow"
- `tests/` — "165 passing tests for reliability"

### 0:55-1:35 — Key Implementation (40 seconds)

**Show:** `src/lead_enrichment/agent/orchestrator.py`

**Say:**  
"The core is the research orchestrator. It crawls websites, discovers relevant pages, extracts clean content, optimizes for token limits, runs structured LLM extraction, discovers missing LinkedIn profiles, and calculates confidence scores."

**Highlight:**
- `research_company()` method
- State management
- Error handling
- Parallel processing support

### 1:35-2:15 — Live Demonstration (40 seconds)

**Show:** Terminal

**Say:**  
"Let me run it against the three target domains."

**Execute:**
```bash
python main.py --domains postman.com supabase.com vapi.ai --output output/output.json
```

**Show:**
- Real-time progress
- Crawling status
- Extraction completion
- Confidence scores
- Output file generated

### 2:15-2:45 — Output Review (30 seconds)

**Show:** `output/output.json` in VS Code

**Say:**  
"The output is structured JSON with metadata, company overviews, target audiences, contact emails, leadership teams with LinkedIn URLs, confidence scores, and supporting evidence."

**Scroll through:**
- Metadata section
- First company (postman.com)
- Leadership with LinkedIn
- Confidence scores

### 2:45-3:00 — Conclusion (15 seconds)

**Show:** GitHub repository

**Say:**  
"The complete solution is on GitHub with comprehensive documentation, 165 passing tests, and all assignment requirements met. I'm excited about the opportunity to contribute to SoftwareBrio. Thank you!"

**Display:**
- GitHub URL: https://github.com/Mehul8864/autonomous-lead-enrichment-agent
- End screen with your name

## Tips for a Great Recording

### Do:
- Speak clearly and confidently
- Keep mouse movements smooth
- Pause briefly between sections
- Show enthusiasm for the technical work
- Keep under 3 minutes

### Don't:
- Read from script word-for-word (use as guide)
- Apologize for code or explain bugs
- Go over time
- Include personal information
- Show API keys or credentials

## Technical Notes

### If Live Demo Fails:
Have a backup plan:
1. Pre-record the terminal output
2. Show a successful test run instead
3. Walk through the sample output file

### If Time is Tight:
Priority order:
1. Introduction (required)
2. Live demo (most impressive)
3. Output review (shows results)
4. Architecture (nice to have)
5. Code walkthrough (can skip)

## After Recording

1. **Review the video**
   - Check audio clarity
   - Verify screen is readable
   - Confirm under 3 minutes
   - No visible credentials

2. **Upload to Loom**
   - Set appropriate privacy settings
   - Get shareable link

3. **Test the link**
   - Open in incognito/private window
   - Verify video plays
   - Check audio and video quality

4. **Include in submission email**

## Common Issues

**Screen too small:**  
- Increase terminal font size
- Use full screen mode
- Zoom VS Code (Ctrl/Cmd +)

**Too fast/slow:**  
- Practice with timer
- Record in sections if needed
- Edit pace in post-production

**Background noise:**  
- Use quiet environment
- Test audio before recording
- Use headset microphone

## Final Checklist

- [ ] Duration under 3 minutes
- [ ] Audio clear
- [ ] Screen readable
- [ ] No credentials visible
- [ ] Shows all three target domains
- [ ] Demonstrates working system
- [ ] Professional and confident
- [ ] Link tested and shareable
