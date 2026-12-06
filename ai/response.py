from langchain_openrouter import ChatOpenRouter
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import StrOutputParser

from dotenv import load_dotenv
from Data_injection import vectorstore
import os

load_dotenv()

api_key = os.getenv("OPENROUTER_API_KEY")

if api_key:
    print("Api key is present")

else:
    print("Api key is not present")


prompt_template = PromptTemplate(template="",
                                 input_variables=[])

parser = StrOutputParser()

model = ChatOpenRouter(model="openrouter/free",
                       temperature=0.5,
                       api_key=api_key)

vectors = vectorstore()

print(vectors.similarity_search("Give me the summary",k = 4))