#  the program creates the metadata for the dataset
#  the metadata is stored in a json file
#  the user need to manually enter the primary keys and foreign keys
#  the program creates the query structure as an empty string and the user need to manually enter the query structure
import pandas as pd
import json

with open('../common_things.json') as f:
    broker=json.load(f)
system = broker["system"]


#  the fucntion identifies the data type of the column
# it is called from the create_metadata function
def infer_data_type(value):
    if pd.api.types.is_integer(value):
        return "integer"
    elif pd.api.types.is_float(value):
        return "float"
    elif pd.api.types.is_bool(value):
        return "boolean"
    elif pd.api.types.is_string_dtype(value):
        if pd.to_datetime(value, errors="coerce").notnull().all():
            return "date"
        elif value.str.isnumeric().all():
            return "integer"
        else:
            return "string"
    else:
        return "unknown"


# the function creates the metadata for the dataset
# it is called from the main function
#  the inputs are the dataset path, primary keys and foreign keys
def create_metadata(dataset, primary_keys=None, foreign_keys=None):
    metadata = {"columns": []}
    df = pd.read_csv(dataset)

    for column in df.columns:
        column_info = {"name": column, "type": infer_data_type(df[column])}
        metadata["columns"].append(column_info)

    if primary_keys:
        metadata["primary_keys"] = primary_keys

    if foreign_keys:
        metadata["foreign_keys"] = foreign_keys
    elif not (foreign_keys):
        metadata["foreign_keys"] = ""
    metadata["query_structure"] = ""
    complete_file = {}
    complete_file[system] = metadata
    return complete_file


# Specify the path to the dataset for chich the metadata is to be generated
dataset_path = "../retailer_2.csv"

# Prompt for primary keys and convert them to a list
#  this is a manual process and the user has to enter the primary keys
primary_keys_input = input("Enter the primary keys : ")
primary_keys = primary_keys_input.split(",") if primary_keys_input else None

# Prompt for foreign keys and convert them to a list
#  this is a manual process and the user has to enter the foreign keys
foreign_keys_input = input("Enter the foreign keys : ")
foreign_keys = foreign_keys_input.split(",") if foreign_keys_input else None

# Create metadata for the dataset
dataset_metadata = create_metadata(dataset_path, primary_keys, foreign_keys)

# Save metadata to a JSON file
with open("data/updated_metafile.json", "w") as file:
    json.dump(dataset_metadata, file)

print("add the query structure to the metadata file before sending it")


