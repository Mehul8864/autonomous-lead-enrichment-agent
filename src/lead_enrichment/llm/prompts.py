"""Extraction prompts for company intelligence."""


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
    source_list = "\n".join(f"- {url}" for url in source_urls)

    prompt = f"""Extract structured company intelligence from the following website content for {domain}.

**IMPORTANT INSTRUCTIONS:**

1. Extract ONLY information explicitly stated in the provided content
2. Do NOT fabricate, guess, or infer information
3. For the company overview, write EXACTLY TWO clear, concise sentences
4. For leadership, only include people explicitly identified with roles
5. Only include LinkedIn URLs if they are explicitly mentioned
6. For emails, only include public business contact addresses
7. If information is not available, leave fields empty or null
8. Provide high confidence only when evidence is clear and explicit

**SOURCE PAGES:**
{source_list}

**WEBSITE CONTENT:**

{content}

**EXTRACTION REQUIREMENTS:**

Company Information:
- Extract the official company name
- Write a two-sentence overview describing what the company does and who they serve
- Identify the industry or sector
- List main products or services
- Note headquarters location ONLY if explicitly stated
- Include the company website URL

Customer Profile:
- Identify target audience and customer segments
- Note ideal company types (B2B, B2C, Enterprise, SMB, etc.)
- Extract buyer personas if mentioned
- List use cases if described
- Identify target industries served

Public Contacts:
- Extract public business email addresses
- Note URLs for contact, support, and sales pages if found

Leadership:
- Extract names and titles of founders, executives, and key team members
- Include LinkedIn URLs ONLY if explicitly provided
- Note the source page where each person was mentioned
- Assign confidence based on clarity of information

Evidence:
- For key claims, provide supporting excerpts from the content
- Reference the source URL for each piece of evidence

Quality Assessment:
- Calculate overall confidence based on:
  * Completeness of information
  * Quality and clarity of sources
  * Agreement between multiple pages
  * Explicit vs. implied information
- List any important fields that could not be extracted
- Note any warnings or limitations

Remember: It's better to leave a field empty than to guess or fabricate information."""

    return prompt
