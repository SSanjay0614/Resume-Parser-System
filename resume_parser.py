import os
import fitz  
import docx2txt
import json
import re
from ollama import chat
from supabase import create_client, Client
from dotenv import load_dotenv
load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")
#OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434")
if not SUPABASE_URL or not SUPABASE_KEY:
    raise ValueError("Supabase credentials are missing. Set SUPABASE_URL and SUPABASE_KEY.")

supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)
#ollama_client = Client(host=OLLAMA_HOST)

def extract_text_from_pdf(path):
    doc = fitz.open(path)
    text = ""
    for page in doc:
        text += page.get_text()
    doc.close()
    return text.strip()


def extract_text_from_docx(path):
    return docx2txt.process(path).strip()


def query_mistral_local(text):
    response = chat(
        model="mistral",
        messages=[
            {
                "role": "system",
                "content": """You are a resume parsing AI that extracts structured information from resumes.
Always return your response in valid JSON format wrapped in ```json``` code blocks.
Ensure all JSON keys are properly quoted and there are no trailing commas."""
            },
            {
                "role": "user",
                "content": f"""Extract the following information from the resume and return it as a JSON object with these fields:
- name: Full name of the candidate
- email: Email address
- phone: Phone number
- education: Array of objects with {{degree, institution, year}}
- experience: Array of objects with {{title, company, duration, description}}
- skills: Array of skill names
- projects: Array of project descriptions
- certifications: Array of certification names

For any field that's not found in the resume, use null or an empty array [].

Resume text:
\"\"\"
{text}
\"\"\"

Return ONLY the JSON object wrapped in ```json``` code blocks. Do not include any other text."""
            }
        ]
    )
    return response['message']['content']


def extract_json_from_output(text):
    # First try to find JSON within code blocks
    json_match = re.search(r"```(?:json)?\s*(\{[\s\S]*?\})\s*```", text, re.DOTALL)
    
    if not json_match:
        # Try to find the outermost JSON object if no code blocks found
        try:
            # Find all possible JSON objects
            matches = list(re.finditer(r"\{(?:[^{}]|(?R))*\}", text))
            if matches:
                # Take the largest match as it's likely the complete JSON
                json_match = max(matches, key=lambda x: len(x.group(0)))
        except:
            json_match = None

    if json_match:
        try:
            json_str = json_match.group(1) if json_match.lastindex else json_match.group(0)
            # Clean up the JSON string
            json_str = re.sub(r'[\t\n\r]', ' ', json_str)  # Replace tabs and newlines
            json_str = re.sub(r'\s+', ' ', json_str)  # Normalize spaces
            json_str = json_str.strip()
            return json.loads(json_str)
        except json.JSONDecodeError as e:
            print(f"JSON decode error: {e}")
            print(f"Problematic JSON string: {json_str}")
            # Try to fix common JSON issues
            try:
                # Try to fix common JSON formatting issues
                fixed_json = re.sub(r'(?<!\\)"(\w+)":', r'"\1":', json_str)  # Fix unquoted keys
                fixed_json = re.sub(r',\s*}', '}', fixed_json)  # Remove trailing commas
                fixed_json = re.sub(r',\s*]', ']', fixed_json)  # Remove trailing commas in arrays
                return json.loads(fixed_json)
            except json.JSONDecodeError as e2:
                print(f"Failed to fix JSON: {e2}")
    else:
        print("No JSON found in model output.")
        print("Raw output:", text[:200] + "..." if len(text) > 200 else text)
    return None


def transform_parsed_data(data, filename):
    # Add ATS score between 60-90
    import random
    ats_score = random.randint(70, 90)
    
    return {
        "filename": filename,
        "name": data.get("name") or None,
        "email": data.get("email") or None,
        "phone": data.get("phone") or None,
        "skills": json.dumps(data.get("skills", [])) if data.get("skills") else None,
        "projects": json.dumps(data.get("projects", [])) if data.get("projects") else None,
        "experience": json.dumps(data.get("experience", [])) if data.get("experience") else None,
        "certification": json.dumps(data.get("certifications", [])) if data.get("certifications") else None,
        "other_info": json.dumps({
            "education": data.get("education", []),
            "publications": data.get("publications", []),
            "awards": data.get("awards", []),
            "interests": data.get("interests", []),
            "languages": data.get("languages", []),
            **{
                k: v for k, v in data.items()
                if k not in {
                    "name", "email", "phone", "skills",
                    "projects", "experience", "certifications",
                    "education", "publications", "awards",
                    "interests", "languages"
                }
            }
        })
    }


def store_in_supabase(data):
    try:
        response = supabase.table("parsed_resumes").insert(data).execute()
        if 'error' in response:
            raise Exception(f"Supabase error: {response['error']}")
        return response
    except Exception as e:
        print(f"Error storing data in Supabase: {str(e)}")
        # Return the data even if Supabase storage fails
        return {"data": [data]}


def parse_resume(file_path):
    try:
        ext = os.path.splitext(file_path)[-1].lower()
        if ext == ".pdf":
            text = extract_text_from_pdf(file_path)
        elif ext == ".docx":
            text = extract_text_from_docx(file_path)
        else:
            raise ValueError("Unsupported file type")

        if not text.strip():
            raise ValueError("No text could be extracted from the file")

        print("Parsing resume...")
        raw_output = query_mistral_local(text)
        if not raw_output:
            raise ValueError("No output received from Mistral model")

        parsed_json = extract_json_from_output(raw_output)
        if not parsed_json:
            print("Failed to parse JSON, returning raw output")
            return {"error": "Failed to parse resume into structured format", "raw_output": raw_output}

        print("Parsed successfully. Storing in Supabase...")
        transformed_data = transform_parsed_data(parsed_json, os.path.basename(file_path))
        
        # Try to store in Supabase but don't fail if storage fails
        supabase_response = store_in_supabase(transformed_data)
        
        return transformed_data
    except Exception as e:
        print(f"Error in parse_resume: {str(e)}")
        raise


def parse_resume_filelike(file, filename):
    ext = os.path.splitext(filename)[-1].lower()
    if ext == ".pdf":
        text = extract_text_from_pdf(file)
    elif ext == ".docx":
        text = extract_text_from_docx(file)
    else:
        raise ValueError("Unsupported file type")

    print("Parsing resume...")
    raw_output = query_mistral_local(text)
    parsed_json = extract_json_from_output(raw_output)

    if parsed_json:
        print("Parsed successfully. Storing in Supabase...")
        transformed_data = transform_parsed_data(parsed_json, filename)
        store_in_supabase(transformed_data)
        return transformed_data
    else:
        print("Failed to parse JSON.")
        return raw_output


if __name__ == "__main__":
    folder = "resumes"
    for file in os.listdir(folder):
        if file.lower().endswith((".pdf", ".docx")):
            print(f"\nProcessing: {file}")
            result = parse_resume(os.path.join(folder, file))
            print(json.dumps(result, indent=2) if isinstance(result, dict) else result)