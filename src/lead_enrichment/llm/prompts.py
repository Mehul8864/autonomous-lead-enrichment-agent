"""Extraction prompts for company intelligence."""

import json


def build_extraction_prompt(domain: str, content: str, source_urls: list[str]) -> str:
    """
    Build comprehensive extraction prompt for company intelligence.

    Args:
        domain: Company domain
        content: Clean, token-optimized website content
        source_urls: List of source URLs included in content

    Returns:
        Formatted extraction prompt
    """
    source_list = "\n".join(f"- {url}" for url in source_urls[:5])  # Limit sources

    # Minimal example matching exact schema
    schema_example = {
        "company_name": "Example Corp",
        "domain": domain,
        "company_overview": "Example Corp builds developer tools for API development. They serve enterprise and SMB customers globally.",
        "industry": "Software",
        "products_or_services": ["API Platform", "Developer Tools", "Integration Solutions"],
        "headquarters": "San Francisco, CA",
        "company_website": f"https://{domain}",
        "customer_profile": {
            "target_audience": "Software developers and engineering teams at B2B companies",
            "customer_segments": ["Enterprise (500+ employees)", "SMB (50-500 employees)"],
            "ideal_company_types": ["B2B SaaS Companies", "Technology Startups", "Financial Services Firms"],
            "buyer_personas": ["CTO", "VP Engineering", "Engineering Manager", "Lead Developer"],
            "use_cases": ["API Development", "Third-party Integration", "Workflow Automation"],
            "target_industries": ["Technology", "Financial Services", "E-commerce"],
        },
        "public_contacts": {
            "contact_emails": ["hello@example.com"],
            "contact_page_url": f"https://{domain}/contact",
            "support_page_url": f"https://{domain}/support",
            "sales_page_url": f"https://{domain}/sales",
        },
        "leadership": [
            {
                "full_name": "Jane Smith",
                "job_title": "CEO & Co-Founder",
                "linkedin_url": "https://linkedin.com/in/janesmith",
                "supporting_source_url": f"https://{domain}/about",
                "confidence": 0.95,
            }
        ],
        "evidence": [
            {
                "field_name": "industry",
                "extracted_value": "Software",
                "source_url": f"https://{domain}/about",
                "supporting_excerpt": "We build software tools for developers",
            }
        ],
        "confidence_score": 0.85,
        "confidence_rationale": "Clear company info found across multiple pages",
        "missing_fields": ["headquarters"],
        "warnings": [],
    }

    prompt = f"""Extract company intelligence for {domain} from the content below.

**CRITICAL: Follow this EXACT JSON schema. All field names and types must match precisely.**

{json.dumps(schema_example, indent=2)}

**RULES:**
1. Extract ONLY explicitly stated information - never fabricate
2. target_audience: a STRING describing who the company serves (look for "for developers", "enterprise teams", "businesses that...", pricing tiers, case studies)
3. customer_segments, ideal_company_types: infer from use cases, pricing pages, case studies
4. confidence must be a NUMBER between 0.0 and 1.0 (not string)
5. leadership: extract ONLY from official About, Team, or Leadership pages - NOT from customer testimonials or unrelated quotes
6. leadership: If a person's name appears in a customer quote or testimonial, do NOT include them as company leadership
7. linkedin_url: extract ONLY if explicitly linked on the page (look for linkedin.com/in/ URLs near names)
8. evidence entries REQUIRE: field_name, extracted_value, source_url, supporting_excerpt
9. domain field is REQUIRED (use: {domain})
10. company_overview: exactly 2 concise sentences - check spelling and grammar
11. confidence_rationale: ALWAYS provide a brief explanation for the confidence score
12. Leave optional fields as null or [] if not found - never guess or fabricate

**SOURCES:**
{source_list}

**CONTENT:**
{content}

Respond with ONLY valid JSON matching the schema above."""

    return prompt
