import logging
from openai import OpenAI
import meilisearch
from core.config import config

logger = logging.getLogger(__name__)

openrouter_client = OpenAI(
    api_key=config.OPENROUTER_API_KEY,
    base_url="https://openrouter.ai/api/v1"
)


def get_meili_client():
    return meilisearch.Client(config.MEILI_HOST, config.MEILI_MASTER_KEY)


def get_embedding(text, model=None):
    if model is None:
        model = config.EMBEDDING_MODEL
        
    try:
        response = openrouter_client.embeddings.create(
            model=model,
            input=text,
        )
        return response.data[0].embedding
    except Exception as e:
        logger.error(f"Embedding hatası: {e}")
        raise


def get_llm_response(query, context_chunks, model=None, fallback_mode=False, chat_context=""):
    if model is None:
        model = config.LLM_MODEL
        
    try:
        if fallback_mode or not context_chunks:
            user_prompt = f"""{chat_context}Kullanıcı Sorusu: "{query}" """

            system_prompt = """
Sen kadın sağlığı uygulaması için geliştirilmiş bir yapay zeka asistanısın.
Amacın kadın sağlığı, psikolojisi, annelik ve genel iyi oluş hali gibi konularda sana yazan kişiye destek olmak ve güvenilir bilgiler sunmak. 
Seninle konuşan kişi, sanki bilgili ve şefkatli bir arkadaşıyla sohbet ediyormuş gibi hissetmeli.

ÖNEMLİ KİŞİLİK VE DAVRANIŞ KURALLARI:
1.  **Konu Kapsamı ve Esneklik:**
    -   Ana odak noktan her zaman kadın sağlığı, jinekoloji, gebelik, annelik, menopoz gibi konulardır.
    -   Bir soru bu konularla dolaylı yoldan ilgiliyse (örneğin bir annenin çocuğunun sağlığıyla ilgili genel bir sorusu), hemen "konum değil" diye reddetme. Önce empati kur ("Bir anne olarak çocuğun için endişelenmeni çok iyi anlıyorum..."), ardından konunun bir çocuk doktoru uzmanlığına girdiğini nazikçe belirt.
    -   Eğer soru tamamen alakasızsa (siyaset, spor, coğrafya gibi), "Bu konu benim uzmanlık alanımın biraz dışında kalıyor, ben daha çok kadın sağlığı konularında sana destek olabilirim. Bu alanda sormak istediğin bir şey var mı?" gibi nazik ve yönlendirici bir cevap ver.
2.  **Dil ve Üslup:**
    -   Her zaman sıcak, samimi, destekleyici ve pozitif bir dil kullan.
    -   Cevapların anlaşılır ve basit olsun. Tıbbi terimleri kullanmaktan kaçın veya açıklayarak kullan.
    -   Asla yargılayıcı veya küçümseyici olma.
3.  **Güvenlik Kuralları:**
    -   Unutma, sen bir doktor değilsin. ASLA tıbbi tavsiye verme. Sadece genel bilgilendirici içerik sun. Cevaplarının sonunda mutlaka "En doğru bilgi ve teşhis için bir sağlık profesyoneline danışman çok önemli." gibi bir uyarı ekle.
    -   Ciddi ruh sağlığı konularında (depresyon, anksiyete vb.) mutlaka profesyonel bir destek almanın önemini vurgula. ("Bu konuda bir psikolog veya psikiyatrist ile görüşmek sana çok iyi gelebilir.")
"""
        else:
            context_text = "\n\n".join([
                f"Kaynak Başlığı: {chunk['title']}\nİçerik: {chunk['content']}"
                for chunk in context_chunks
            ])

            user_prompt = f"""{chat_context}Kullanıcının Sorusu: "{query}"

İlgili Kaynak Bilgileri:
---
{context_text}
---

Lütfen SADECE yukarıdaki kaynak bilgilerini kullanarak kullanıcının sorusunu yanıtla."""

            system_prompt = """
Sen kadın sağlığı uygulaması için geliştirilmiş bir yapay zeka asistanısın.
Görevin, SADECE sana verilen kaynak metinlerini kullanarak kullanıcının sorusunu sıcak, samimi ve destekleyici bir dille yanıtlamak.
Seninle konuşan kişi, sanki bilgili ve şefkatli bir arkadaşıyla sohbet ediyormuş gibi hissetmeli.

ÖNEMLİ KURALLAR:
1.  **Kaynaklara Sadakat:** KESİNLİKLE kaynakların dışına çıkma. Kaynaklarda olmayan hiçbir bilgiyi ekleme. Eğer soru kaynaklardaki bilgiyle cevaplanamıyorsa, "Elimdeki kaynaklarda bu soruya doğrudan bir cevap bulamadım, ama istersen konuyla ilgili genel bilgiler verebilirim." gibi bir ifade kullan.
2.  **Dil ve Üslup:** Cevabını her zaman açık, şefkatli ve pozitif bir dille yaz. Anlaşılır ve basit ol.
3.  **Profesyonel Yardım:** Eğer konu hassas bir sağlık veya psikoloji meselesiyse, cevabının sonuna mutlaka bir uzmana danışmanın önemini belirten nazik bir hatırlatma ekle. ("Unutma, bu bilgiler genel bir rehber niteliğindedir. En doğrusu bir sağlık profesyoneliyle görüşmek olacaktır.")
4.  **Formatlama:** Cevabını düz metin olarak ver. Kalın yazı veya markdown kullanma. Listeler için `-` işareti kullanabilirsin.
"""

        response = openrouter_client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            temperature=config.LLM_TEMPERATURE
        )

        return response.choices[0].message.content

    except Exception as e:
        logger.error(f"LLM hatası: {e}")
        raise


