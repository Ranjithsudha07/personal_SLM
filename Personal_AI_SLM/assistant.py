
import json
import importlib.util
import threading
from pathlib import Path

from config import MODEL_DIR, PROFILE_PATH, MAX_NEW_TOKENS


_tokenizer = None
_model = None
_load_lock = threading.Lock()
_generation_lock = threading.Lock()


def _model_is_available():
    model_path = Path(MODEL_DIR)
    has_weights = any(model_path.glob("*.safetensors")) or any(
        model_path.glob("pytorch_model*.bin")
    )
    return (
        has_weights
        and importlib.util.find_spec("torch") is not None
        and importlib.util.find_spec("transformers") is not None
    )


def _profile_answer(question, profile):
    question_lower = question.casefold()

    def matches(*terms):
        return any(term in question_lower for term in terms)

    if matches("project", "projects", "ப்ராஜெக்ட்", "திட்டம்", "திட்டங்கள்"):
        return "My projects include: " + ", ".join(profile.get("projects", [])) + "."
    if matches("skill", "skills", "திறமை", "திறன்கள்", "என்னென்ன தெரியும்"):
        return "My skills are: " + ", ".join(profile.get("skills", [])) + "."
    if matches("college", "கல்லூரி", "கல்லூரியில்"):
        return f"I study at {profile.get('college', 'a college not listed in my profile')}."
    if matches("department", "degree", "course", "பிரிவு", "படிப்பு"):
        return (
            f"I study {profile.get('degree', profile.get('department', ''))} "
            f"at {profile.get('college', '')}."
        ).strip()
    if matches("location", "where do i live", "ஊர்", "எங்கே", "எங்கு"):
        return f"My location is {profile.get('location', 'not listed in my profile')}."
    if matches("name", "who am i", "என் பெயர்", "என்னுடைய பெயர்"):
        return f"My name is {profile.get('name', 'not listed in my profile')}."
    if matches("career", "goal", "லட்சியம்", "இலக்கு"):
        return f"My career goal is {profile.get('career_goal', 'not specified')}."
    if matches("interest", "hobby", "விருப்பம்", "ஆர்வம்"):
        interests = profile.get("interests", [])
        return "My interests are: " + ", ".join(interests) + "."
    if matches("github", "git hub"):
        return profile.get("online_profiles", {}).get("github", "My GitHub profile is not listed.")
    if matches("linkedin", "linked in"):
        return profile.get("online_profiles", {}).get("linkedin", "My LinkedIn profile is not listed.")
    if matches("10th", "tenth", "பத்தாம்"):
        education = profile.get("education", {}).get("10th", {})
        return (
            f"I studied at {education.get('school', 'a school not listed')} "
            f"and scored {education.get('percentage', 'a percentage not listed')} in 10th."
        )
    if matches("12th", "twelfth", "பன்னிரண்டாம்"):
        education = profile.get("education", {}).get("12th", {})
        return (
            f"I studied at {education.get('school', 'a school not listed')} "
            f"and scored {education.get('percentage', 'a percentage not listed')} in 12th."
        )
    if matches("about me", "about yourself", "உன்னைப் பற்றி", "என்னைப் பற்றி"):
        return (
            f"I'm {profile.get('name', 'Ranjith')}, from {profile.get('location', 'India')}. "
            f"I study {profile.get('degree', profile.get('department', ''))} at "
            f"{profile.get('college', '')}. My skills include "
            f"{', '.join(profile.get('skills', []))}."
        ).strip()

    return (
        "I can answer questions about my name, location, college, studies, "
        "skills, projects, interests, and education. Try asking about one of those."
    )


def _load_model():
    global _tokenizer, _model

    if _model is not None:
        return _tokenizer, _model

    with _load_lock:
        if _model is None:
            import torch
            from transformers import AutoModelForCausalLM, AutoTokenizer

            device_type = "cuda" if torch.cuda.is_available() else "cpu"
            model_dtype = torch.float16 if device_type == "cuda" else torch.float32

            print(f"Loading Personal AI Model on {device_type.upper()}...")
            tokenizer = AutoTokenizer.from_pretrained(MODEL_DIR)
            model = AutoModelForCausalLM.from_pretrained(
                MODEL_DIR,
                torch_dtype=model_dtype,
                device_map="auto"
            )
            model.eval()
            _tokenizer = tokenizer
            _model = model
            print("Personal AI Model loaded successfully!")

    return _tokenizer, _model


# =====================================
# STEP 4: GENERATE ANSWER
# =====================================

def generate_answer(question):

    # Read personal data
    with open(PROFILE_PATH, "r", encoding="utf-8") as file:
        profile = json.load(file)

    if not _model_is_available():
        return _profile_answer(question, profile)

    # Convert profile to text
    personal_data = json.dumps(
        profile,
        indent=2,
        ensure_ascii=False
    )

    # Create system instructions
    system_prompt = f"""
You are a Personal AI Assistant.

You must answer questions about the user
using the personal information below.

PERSONAL INFORMATION:

{personal_data}

INSTRUCTIONS:

1. Use the supplied personal information.
2. Never invent personal facts.
3. If the information is missing, say:
   I don't have that information in my profile.
4. Give direct and simple answers.
5. Understand different ways of asking the same question.
6. Do not confuse the assistant with the user.
"""

    # Create conversation
    messages = [
        {
            "role": "system",
            "content": system_prompt
        },
        {
            "role": "user",
            "content": question
        }
    ]

    # Convert conversation into prompt text
    with _generation_lock:
        import torch

        tokenizer, model = _load_model()

        prompt = tokenizer.apply_chat_template(
            messages,
            tokenize=False,
            add_generation_prompt=True
        )

        encoded = tokenizer(
            prompt,
            return_tensors="pt"
        )

        input_ids = encoded["input_ids"].to(
            model.get_input_embeddings().weight.device
        )
        attention_mask = encoded["attention_mask"].to(input_ids.device)

        with torch.inference_mode():
            outputs = model.generate(
                input_ids=input_ids,
                attention_mask=attention_mask,
                max_new_tokens=MAX_NEW_TOKENS,
                do_sample=False,
                repetition_penalty=1.1,
                pad_token_id=tokenizer.eos_token_id
            )

        answer_tokens = outputs[0][input_ids.shape[1]:]
        answer = tokenizer.decode(answer_tokens, skip_special_tokens=True)
        return answer.strip()
