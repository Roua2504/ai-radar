# hello.py - your first AI program: Python asks your local model a question.

# Bring in the "ollama" library (installed in Step 3).
# It lets Python talk to the Ollama app running on this PC.
import ollama

# The prompt: the question we send to the model.
# Be specific, small models guess wrong when a word has several meanings.
question = "In large language models, what is a token? Answer in 2 sentences."

# Send the question to the model and wait for its reply.
#   model    = which downloaded model to use
#   messages = the conversation so far; here, one message from the user (you)
response = ollama.chat(
    model="llama3.2",
    messages=[{"role": "user", "content": question}],
)

# The reply holds a lot of information; take only the answer text and show it.
print(response["message"]["content"])
