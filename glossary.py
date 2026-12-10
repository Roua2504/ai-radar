# glossary.py - simple explanations of words you meet in AI news.
#
# Written by hand on purpose: the local model sometimes invents meanings
# (it once said MCP = "Mesh Compression Protocol"). A fixed list never guesses.
# Add your own words as you learn them!

import re

GLOSSARY = {
    "LLM": "Large Language Model: an AI that reads and writes text, like ChatGPT or Claude.",
    "agent": "An AI that doesn't only answer, it acts: it uses tools, clicks, searches, runs code.",
    "MCP": "Model Context Protocol: a standard 'plug' that lets an AI use other apps and tools.",
    "RAG": "The AI first searches your documents, then answers using what it found.",
    "fine-tun": "Teaching an existing AI model extra skills by training it a bit more on new examples.",
    "LoRA": "A cheap way to fine-tune: you train a small add-on instead of the whole model.",
    "GGUF": "A file format to run AI models on a normal PC (it's what Ollama uses).",
    "quantiz": "Shrinking a model by storing its numbers with less precision, so it runs on smaller PCs.",
    "open-source": "The code or model is public: anyone can download, use and change it.",
    "open source": "The code or model is public: anyone can download, use and change it.",
    "open-weight": "The trained model file is public, so you can run it yourself.",
    "embedding": "Turning text into a list of numbers, so the computer can measure how similar two texts are.",
    "transformer": "The model design behind almost all modern AI (the T in GPT).",
    "attention": "The part of a transformer that decides which words to focus on.",
    "diffusion": "A way to make images or videos: start from random noise and clean it step by step.",
    "multimodal": "An AI that understands several kinds of input: text, images, sound, video.",
    "vision-language": "An AI that can look at images and talk about them.",
    "text-to-video": "You write a sentence, the AI makes a video of it.",
    "image-to-video": "You give a picture, the AI makes it move.",
    "text-to-speech": "The AI reads text out loud with a natural voice.",
    "speech recognition": "The AI writes down what someone says (speech to text).",
    "benchmark": "A standard test used to compare AI models with each other.",
    "reinforcement learning": "Training by trial and error: the AI gets rewards for good actions.",
    "RLHF": "Training an AI with human ratings of its answers, to make it more helpful.",
    "reasoning": "Thinking in several steps before answering, like solving a puzzle.",
    "hallucinat": "When an AI confidently says something false or invented.",
    "token": "A small piece of text (a word or part of a word) that an AI reads and writes.",
    "parameter": "One of the billions of numbers a model learned. More usually means smarter but heavier.",
    "inference": "Using a trained model to get answers (as opposed to training it).",
    "GPU": "A graphics chip. AI runs much faster on it than on a normal processor.",
    "WebGPU": "Lets a website use your graphics chip, so AI can run inside the browser.",
    "API": "A door for programs: a web address that gives data or AI answers to code.",
    "SDK": "A ready-made toolbox of code to use a service more easily.",
    "Blender": "A free app to design 3D objects, scenes and animations.",
    "Ollama": "The free app you use to run AI models on your own PC.",
    "Hugging Face": "The website where people share AI models, like GitHub for models.",
    "MoE": "Mixture of Experts: a big model where only a few 'expert' parts work on each question, so it's faster.",
    "chatbot": "A program you chat with in normal language.",
    "dataset": "A big collection of examples used to train or test an AI.",
    "prompt": "The text or question you give to an AI.",
    "pipeline": "A chain of steps where each step's output feeds the next one.",
    "robot": "A machine that moves in the real world, here controlled by AI.",
}


def find_words(*texts, limit=3):
    # Return up to `limit` (word, explanation) pairs found in the given texts.
    joined = " ".join(t for t in texts if t)
    found = []
    for word, explanation in GLOSSARY.items():
        # \b = start of a word, so "token" doesn't match inside "tokenless"... mostly :)
        if re.search(r"\b" + re.escape(word), joined, flags=re.IGNORECASE):
            label = word.rstrip("-").replace("fine-tun", "fine-tuning") \
                        .replace("quantiz", "quantization").replace("hallucinat", "hallucination")
            if label not in [w for w, _ in found] and explanation not in [e for _, e in found]:
                found.append((label, explanation))
        if len(found) == limit:
            break
    return found
