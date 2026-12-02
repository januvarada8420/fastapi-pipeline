from pymongo import MongoClient
uri = "mongodb+srv://admin:admin@cluster0.zylqbe3.mongodb.net/"
client = MongoClient(uri)
try:
    client.admin.command("ping")
    print("Connected successfully")
    client.close()

except Exception as e:
    raise Exception(
        "The following error occurred: ", e)