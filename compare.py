# compare.py - Step 6: a small model (1B) against a bigger one (3B).
#
# "1B" = 1 billion parameters (the numbers the model learned during training).
# More parameters usually means a cleverer model, but a slower and bigger one.
# We ask both models the same questions and compare speed and answer quality.

import ollama

MODELS = ["llama3.2:1b", "llama3.2"]  # "llama3.2" with no tag is the 3B version

QUESTIONS = [
    # 1. Easy: explaining a known idea.
    "In large language models, what is a token? Answer in 2 sentences.",
    # 2. Reasoning: needs several steps of thinking. The correct answer is 5 minutes.
    "If 5 machines make 5 widgets in 5 minutes, how long do 100 machines take "
    "to make 100 widgets? Explain briefly, then give the answer.",
    # 3. Summarising: the job AI Radar will do every day.
    "Summarise this in one sentence for a busy engineer: 'Researchers released a "
    "1-billion-parameter open model that runs on a phone, scores close to models "
    "three times larger on reasoning tests, and is free for commercial use.'",
]

NS_PER_SECOND = 1_000_000_000


def warm_up(model):
    # Load the model into memory first, so loading time doesn't spoil the speed test.
    ollama.chat(model=model, messages=[{"role": "user", "content": "Hi"}])


def ask(model, question):
    response = ollama.chat(
        model=model,
        messages=[{"role": "user", "content": question}],
        options={"temperature": 0},  # 0 = no randomness, so the comparison is fair
    )
    tokens_out = response["eval_count"]
    seconds = response["eval_duration"] / NS_PER_SECOND
    return response["message"]["content"], tokens_out / seconds, seconds


for model in MODELS:
    print(f"Loading {model} ...")
    warm_up(model)

speeds = {model: [] for model in MODELS}

for number, question in enumerate(QUESTIONS, start=1):
    print("\n" + "=" * 70)
    print(f"QUESTION {number}: {question}")
    for model in MODELS:
        answer, speed, seconds = ask(model, question)
        speeds[model].append(speed)
        print(f"\n--- {model}  ({speed:.1f} tokens/s, {seconds:.1f} s) ---")
        print(answer)

print("\n" + "=" * 70)
print("AVERAGE WRITING SPEED")
for model in MODELS:
    average = sum(speeds[model]) / len(speeds[model])
    print(f"  {model:<14} {average:.1f} tokens/s")
