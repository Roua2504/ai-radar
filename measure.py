# measure.py - Step 5: how many tokens does the model use, and how fast is this PC?
#
# Every answer from Ollama comes with measurements, not only the text.
# Times are given in nanoseconds (1 second = 1,000,000,000 ns).

import ollama

MODEL = "llama3.2"
QUESTION = "In large language models, what is a token? Answer in 3 sentences."

NS_PER_SECOND = 1_000_000_000


def ask_and_measure(run_number):
    response = ollama.chat(
        model=MODEL,
        messages=[{"role": "user", "content": QUESTION}],
    )

    # How many tokens went in (your prompt) and came out (the answer).
    tokens_in = response["prompt_eval_count"]
    tokens_out = response["eval_count"]

    # How long each part took, converted from nanoseconds to seconds.
    load_seconds = response["load_duration"] / NS_PER_SECOND          # loading the model into memory
    reading_seconds = response["prompt_eval_duration"] / NS_PER_SECOND  # reading your prompt
    writing_seconds = response["eval_duration"] / NS_PER_SECOND         # writing the answer
    total_seconds = response["total_duration"] / NS_PER_SECOND

    # Speed: tokens per second. Writing is the number people usually quote.
    writing_speed = tokens_out / writing_seconds
    reading_speed = tokens_in / reading_seconds

    print(f"\n=== Run {run_number} ===")
    print(response["message"]["content"])
    print()
    print(f"Tokens in (your prompt):    {tokens_in}")
    print(f"Tokens out (the answer):    {tokens_out}")
    print(f"Loading the model:          {load_seconds:.2f} s")
    print(f"Reading the prompt:         {reading_seconds:.2f} s  ({reading_speed:.0f} tokens/s)")
    print(f"Writing the answer:         {writing_seconds:.2f} s  ({writing_speed:.1f} tokens/s)")
    print(f"Total:                      {total_seconds:.2f} s")


# Run 1 may include loading the model from disk; run 2 finds it already in memory.
ask_and_measure(1)
ask_and_measure(2)
