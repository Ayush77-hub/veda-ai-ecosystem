import google.generativeai as genai
genai.configure(api_key="AIzaSyCU5CCRusbgAOxgJblXAa1XFj-K1gisI18")
print("Models available to this key:")
for m in genai.list_models():
    print(f"- {m.name}")
