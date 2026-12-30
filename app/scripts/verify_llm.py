from app.llm.client import (
    generate_response,
    get_model_name,
)


def verify():

    prompt = """
    You are an IT incident troubleshooting assistant.

    A scheduled automation failed because it could
    not connect to a SQL database.

    Suggest three possible causes and three
    diagnostic steps.

    Do not assume that any cause is confirmed.
    """

    print(f"Model: {get_model_name()}")

    print("\nSending request to Gemini...\n")

    response = generate_response(prompt)

    print("===== LLM RESPONSE =====\n")

    print(response)

    print("\nLLM connectivity verification passed!")


if __name__ == "__main__":
    verify()