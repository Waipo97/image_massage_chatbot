import telebot
from PIL import Image, ImageOps
from dotenv import load_dotenv
mport io
import os
import requests
from transformers import pipeline

TOKEN = '8726858876:AAEEcNY-y34R8jTNvBBI_BOf908w5JZC8Wo'
HF_TOKEN = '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'  # Replace with your Hugging Face API token

bot = telebot.TeleBot(TOKEN)

# Load NLP models (download once, reuse)
sentiment_analyzer = pipeline("sentiment-analysis", model="distilbert-base-uncased-finetuned-sst-2-english")
zero_shot_classifier = pipeline("zero-shot-classification", model="facebook/bart-large-mnli")

# Hugging Face API for image generation (free tier available)
HF_API_TOKEN = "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"  # Get from huggingface.co
HF_API_URL = "https://api-inference.huggingface.co/models/stabilityai/stable-diffusion-2"

@bot.message_handler(commands=['start'])
def send_welcome(message):
    help_text = """
Hi! I'm Wenda Bot. Here's what I can do:

**Image Commands:**
/invert - Send a photo and I'll invert the colors
/generate <prompt> - Generate an image from text (e.g., /generate a cat in space)

**Text Analysis:**
/sentiment <text> - Analyze sentiment (positive/negative/neutral)
/classify <text> - Classify text intent

**Chat:**
Just send me any message and I'll respond!

Example: /sentiment I love this bot!
    """
    bot.send_message(message.chat.id, help_text)

@bot.message_handler(commands=['invert'])
def invert_instruction(message):
    bot.reply_to(message, "Send me a photo and I'll invert its colors!")

@bot.message_handler(content_types=['photo'])
def photo_handler(message):
    try:
        photo_info = message.photo[-1]
        file_id = photo_info.file_id
        file_info = bot.get_file(file_id)
        downloaded_file = bot.download_file(file_info.file_path)
        
        # Invert the image
        image = Image.open(io.BytesIO(downloaded_file))
        inverted_image = ImageOps.invert(image.convert('RGB'))
        
        # Save and send back
        temp_path = 'inverted_image.jpg'
        inverted_image.save(temp_path)
        
        with open(temp_path, 'rb') as f:
            bot.send_photo(message.chat.id, f, caption="✨ Inverted image!")
        os.remove(temp_path)
    except Exception as e:
        bot.reply_to(message, f"Error processing image: {str(e)}")

@bot.message_handler(commands=['generate'])
def generate_image(message):
    prompt = message.text.replace('/generate', '').strip()
    
    if not prompt:
        bot.reply_to(message, "Usage: /generate <your description>\nExample: /generate a sunset over mountains")
        return
    
    if not HF_API_TOKEN or HF_API_TOKEN == "YOUR_HUGGINGFACE_API_TOKEN":
        bot.reply_to(message, "Image generation not configured. Owner needs to set HuggingFace API token.")
        return
    
    try:
        bot.send_message(message.chat.id, "Generating image... this may take 10-20 seconds")
        
        headers = {"Authorization": f"Bearer {HF_API_TOKEN}"}
        payload = {"inputs": prompt}
        
        response = requests.post(HF_API_URL, headers=headers, json=payload)
        
        if response.status_code == 200:
            image = Image.open(io.BytesIO(response.content))
            temp_path = 'generated_image.jpg'
            image.save(temp_path)
            
            with open(temp_path, 'rb') as f:
                bot.send_photo(message.chat.id, f, caption=f"Generated: {prompt}")
            os.remove(temp_path)
        else:
            bot.reply_to(message, f"Generation failed: {response.text}")
    except Exception as e:
        bot.reply_to(message, f"Error: {str(e)}")

@bot.message_handler(commands=['sentiment'])
def analyze_sentiment(message):
    text = message.text.replace('/sentiment', '').strip()
    
    if not text:
        bot.reply_to(message, "Usage: /sentiment <your text>\nExample: /sentiment I love this!")
        return
    
    try:
        result = sentiment_analyzer(text)
        label = result[0]['label']
        confidence = round(result[0]['score'] * 100, 2)
        
        emoji_map = {'POSITIVE': '😊', 'NEGATIVE': '😞', 'NEUTRAL': '😐'}
        emoji = emoji_map.get(label, '❓')
        
        response = f"{emoji} **Sentiment Analysis**\n\nText: {text}\nSentiment: {label}\nConfidence: {confidence}%"
        bot.reply_to(message, response)
    except Exception as e:
        bot.reply_to(message, f"Error: {str(e)}")

# TEXT CLASSIFICATION
@bot.message_handler(commands=['classify'])
def classify_text(message):
    text = message.text.replace('/classify', '').strip()
    
    if not text:
        bot.reply_to(message, "Usage: /classify <your text>\nExample: /classify Can you help me with Python?")
        return
    
    try:
        # Define categories to classify into
        categories = ["greeting", "question", "statement", "request", "complaint"]
        
        result = zero_shot_classifier(text, categories)
        label = result['labels'][0]
        confidence = round(result['scores'][0] * 100, 2)
        
        response = f"**Text Classification**\n\nText: {text}\nCategory: {label}\nConfidence: {confidence}%"
        bot.reply_to(message, response)
    except Exception as e:
        bot.reply_to(message, f"Error: {str(e)}")

#GENERAL CHAT
@bot.message_handler(func=lambda message: True)
def echo(message):
    bot.reply_to(message, f"You said: {message.text}\n\nType /start for available commands!")

# Run bot
if __name__ == "__main__":
    print("Wenda Bot is running...")
    bot.polling()