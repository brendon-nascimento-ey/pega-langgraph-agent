from langchain_openai import AzureChatOpenAI
import os

os.environ['API_KEY'] = ''
os.environ['AZURE_ENDPOINT'] = ''
os.environ['OPENAI_API_VERSION'] = ''
os.environ['MODEL'] = ''

llm = AzureChatOpenAI(
    api_key = os.getenv("API_KEY"),
    azure_endpoint = os.getenv("AZURE_ENDPOINT"),
    openai_api_version = os.getenv("OPENAI_API_VERSION"),
    model = os.getenv("MODEL"),
    temperature = 0
)