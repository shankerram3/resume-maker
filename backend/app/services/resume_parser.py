import json
import re
from typing import Optional
from openai import OpenAI
from app.core.config import settings
from app.schemas.resume import (
    ExtractedResumeData,
    ContactInfo,
    WorkExperience,
    Education
)

class ResumeParser:
    """AI-powered resume parser using OpenAI GPT"""

    def __init__(self):
        self.client = None
        if settings.openai_api_key:
            self.client = OpenAI(api_key=settings.openai_api_key)

    def parse_resume(self, text: str) -> ExtractedResumeData:
        """
        Parse resume text using AI or fallback to rule-based parsing

        Args:
            text: Extracted text from resume PDF

        Returns:
            Structured resume data
        """
        if self.client:
            try:
                return self._parse_with_ai(text)
            except Exception as e:
                print(f"AI parsing failed: {e}, falling back to rule-based parsing")
                return self._parse_with_rules(text)
        else:
            return self._parse_with_rules(text)

    def _parse_with_ai(self, text: str) -> ExtractedResumeData:
        """Parse resume using OpenAI GPT"""

        prompt = f"""
You are a resume parsing assistant. Extract structured information from the following resume text.
Return ONLY a valid JSON object with this exact structure (no additional text):

{{
  "contact_info": {{
    "name": "string or null",
    "email": "string or null",
    "phone": "string or null",
    "location": "string or null",
    "linkedin": "string or null",
    "github": "string or null",
    "website": "string or null"
  }},
  "summary": "string or null",
  "work_experience": [
    {{
      "company": "string",
      "position": "string",
      "start_date": "string or null",
      "end_date": "string or null (use 'Present' for current)",
      "location": "string or null",
      "description": ["bullet point 1", "bullet point 2"]
    }}
  ],
  "education": [
    {{
      "institution": "string",
      "degree": "string",
      "field_of_study": "string or null",
      "start_date": "string or null",
      "end_date": "string or null",
      "gpa": "string or null",
      "location": "string or null"
    }}
  ],
  "skills": ["skill1", "skill2"],
  "certifications": ["cert1", "cert2"],
  "languages": ["language1", "language2"]
}}

Resume text:
{text}
"""

        response = self.client.chat.completions.create(
            model="gpt-4",
            messages=[
                {"role": "system", "content": "You are a helpful assistant that extracts structured data from resumes. Always respond with valid JSON only."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.1,
        )

        result_text = response.choices[0].message.content.strip()

        # Remove markdown code blocks if present
        if result_text.startswith("```json"):
            result_text = result_text[7:]
        if result_text.startswith("```"):
            result_text = result_text[3:]
        if result_text.endswith("```"):
            result_text = result_text[:-3]
        result_text = result_text.strip()

        parsed_data = json.loads(result_text)

        return ExtractedResumeData(
            contact_info=ContactInfo(**parsed_data.get("contact_info", {})),
            summary=parsed_data.get("summary"),
            work_experience=[WorkExperience(**exp) for exp in parsed_data.get("work_experience", [])],
            education=[Education(**edu) for edu in parsed_data.get("education", [])],
            skills=parsed_data.get("skills", []),
            certifications=parsed_data.get("certifications", []),
            languages=parsed_data.get("languages", []),
            raw_text=text
        )

    def _parse_with_rules(self, text: str) -> ExtractedResumeData:
        """Fallback rule-based parsing when AI is not available"""

        # Extract email
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        emails = re.findall(email_pattern, text)
        email = emails[0] if emails else None

        # Extract phone
        phone_pattern = r'(\+\d{1,3}[-.]?)?\(?\d{3}\)?[-.]?\d{3}[-.]?\d{4}'
        phones = re.findall(phone_pattern, text)
        phone = phones[0] if isinstance(phones[0], str) else ''.join(phones[0]) if phones else None

        # Extract name (first line often contains name)
        lines = [line.strip() for line in text.split('\n') if line.strip()]
        name = lines[0] if lines else None

        # Extract skills (look for common skill section headers)
        skills = []
        skills_section = re.search(r'(?i)(skills|technical skills|core competencies)[\s:]*(.+?)(?=\n\n|\n[A-Z]|$)', text, re.DOTALL)
        if skills_section:
            skills_text = skills_section.group(2)
            # Split by common delimiters
            skills = [s.strip() for s in re.split(r'[,•|;\n]', skills_text) if s.strip()]

        contact_info = ContactInfo(
            name=name,
            email=email,
            phone=phone
        )

        return ExtractedResumeData(
            contact_info=contact_info,
            summary=None,
            work_experience=[],
            education=[],
            skills=skills[:20],  # Limit to 20 skills
            certifications=[],
            languages=[],
            raw_text=text
        )
