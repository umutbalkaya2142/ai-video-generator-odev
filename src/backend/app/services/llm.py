import os
import json
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

def generate_story_and_prompts(topic: str, story_type: str = "Genel", image_count: int = 5) -> dict:
    prompt = f"""
    Sen profesyonel bir senaristisin. 
    Ana Konu ve Unsurlar: {topic}
    Tür: {story_type}
    
    Görevlerin:
    1. Belirtilen 'Ana Konu ve Unsurlar'ı kusursuzca harmanlayarak yaklaşık 120-150 kelimelik, sürükleyici, Türkçe bir hikaye yaz. Hikaye {story_type} tonunda olmalıdır. Sadece kelimeleri geçirme, onları hikayenin merkezine oturt.
    2. Bu hikaye için tam {image_count} adet görsel promptu oluştur. 
    
    GÖRSEL TALİMATI: Promptlar İNGİLİZCE olmalı ve çok detaylı yazılmalıdır. Türüne göre şu stilleri KESİNLİKLE kullan:
    - Tür "Korku" ise: "Highly detailed photorealistic, dark, eerie, scary, cinematic lighting, horror movie scene..."
    - Tür "Çocuk" ise: "A high-quality 3D Disney/Pixar animation style scene, vibrant colors, cute, magical..."
    - Tür "Belgesel" ise: "National Geographic photography style, extremely realistic, 8k resolution, documentary footage..."
    - Diğerleri için: Hikayenin moduna en uygun sinematik stili seç.
    
    Çıktın SADECE şu JSON formatında olmalı:
    {{
        "story": "Hikaye metni...",
        "prompts": [
            "Scene 1 detailed English prompt...", 
            ... (tam {image_count} adet olacak)
        ]
    }}
    """
    
    with genai.Client(api_key=os.environ["GEMINI_API_KEY"], http_options=types.HttpOptions(timeout=60_000)) as client:
        response = client.models.generate_content(
            model=os.getenv("GEMINI_MODEL") or "gemini-3.1-flash-lite",
            contents=prompt,
            config=types.GenerateContentConfig(response_mime_type="application/json"),
        )
    if not response.text:
        raise ValueError("Gemini geçerli bir senaryo döndürmedi")
    return json.loads(response.text)
