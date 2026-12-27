"""Free text (Hindi, Hinglish or English) to CustomerReply JSON, using LangChain."""
from langchain_core.prompts import ChatPromptTemplate
from langchain_ollama import ChatOllama

from . import config, rules
from .schemas import CustomerReply

SYSTEM = """You turn one phone reply from a customer of an appliance repair service into JSON.
Rules:
- Use null for anything the customer did not say. Never guess.
- appliance_problem: only a fault with the appliance, translated to short English.
- landmark: only a place near the home, in English letters.
- question: only if the customer asks something; translate it to English and set intent to "question".
- urgent: true only for burning, smoke, sparks, electric shock or gas."""

PROMPT = ChatPromptTemplate.from_messages([
    ("system", SYSTEM),
    ("human", "We asked about: problem\nReply: AC se paani tapak raha hai"),
    ("ai", '{{"language":"hinglish","intent":"give_details","appliance_problem":"AC is dripping water","landmark":null,'
           '"preferred_slot":null,"slot_certainty":"none","urgent":false,"question":null}}'),
    ("human", "We asked about: landmark\nReply: गांधी पार्क के सामने"),
    ("ai", '{{"language":"hi","intent":"give_details","appliance_problem":null,"landmark":"Opposite Gandhi Park",'
           '"preferred_slot":null,"slot_certainty":"none","urgent":false,"question":null}}'),
    ("human", "We asked about: landmark\nReply: Do you take cards?"),
    ("ai", '{{"language":"en","intent":"question","appliance_problem":null,"landmark":null,'
           '"preferred_slot":null,"slot_certainty":"none","urgent":false,"question":"Do you take cards?"}}'),
    ("human", "We asked about: {asked}\nReply: {text}"),
])


def chat_model() -> ChatOllama:
    # temperature 0 for repeatable output; the small context keeps memory low on a laptop.
    return ChatOllama(model=config.LLM_MODEL, temperature=0, num_ctx=2048, num_predict=300, keep_alive="15m")


def understand(text: str, asked: str, current_slot: str) -> tuple[CustomerReply, str]:
    """Return the structured reply and who produced it: 'rules', 'llm' or 'fallback'."""
    if quick := rules.quick_read(text, asked, current_slot):
        return quick, "rules"
    try:
        chain = PROMPT | chat_model().with_structured_output(CustomerReply, method="json_schema")
        reply = chain.invoke({"asked": asked, "text": text}, config={"run_name": "extract_reply"})
        return rules.check_model(reply, text, asked), "llm"
    except Exception:
        if config.strict():
            raise
        # Model down: keep the call alive by storing the customer's own words for the field we asked about.
        reply = CustomerReply(language=rules.guess_language(text), intent="give_details")
        if rules.QUESTION.search(text):
            pass  # check_model turns it into a question, not a "problem" called "how much is it?"
        elif asked == "problem":
            reply.appliance_problem = text
        elif asked == "landmark":
            reply.landmark = text
        return rules.check_model(reply, text, asked), "fallback"
