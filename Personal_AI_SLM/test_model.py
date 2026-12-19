
from assistant import generate_answer

questions = [
    "What is my name?",
    "Which college am I studying at?",
    "What is my department?",
    "What are my programming skills?",
    "What projects have I developed?",
    "What is my career goal?",
    "What is my favourite food?"
]

print("\n================================")
print("       PERSONAL AI TEST")
print("================================")

for question in questions:

    print("\nQuestion:", question)

    answer = generate_answer(question)

    print("Answer:", answer)

    print("-" * 60)

print("\nAll test questions completed!")
