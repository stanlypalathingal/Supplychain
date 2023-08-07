import json

def compare_and_append(file1, file2, output_file):
    with open(file1, "r") as f1, open(file2, "r") as f2:
        data1 = json.load(f1)
        data2 = json.load(f2)

    # print(data1.keys().items())
  
    # Compare and append if the keys are the same
    if (
        data1.get("columns") == data2.get("columns") and
        data1.get("primary_keys") == data2.get("primary_keys") and
        data1.get("foreign_keys") == data2.get("foreign_keys") and
        data1.get("query_structure") == data2.get("query_structure")
    ):
        append_or_update(output_file, data2)

def remove_key(file, key_to_remove, output_file):
    with open(file, "r") as f:
        data = json.load(f)

    # Remove the specified key
    if key_to_remove in data:
        data.pop(key_to_remove)

    with open(output_file, "w") as outfile:
        json.dump(data, outfile)

def append_or_update(file, data_to_append):
    try:
        with open(file, "r") as f:
            existing_data = json.load(f)
    except FileNotFoundError:
        existing_data = {}

    for key, value in data_to_append.items():
        if key in existing_data:
            existing_data[key].update(value)
        else:
            existing_data[key] = value

    with open(file, "w") as f:
        json.dump(existing_data, f)

if __name__ == "__main__":
    sample_metadata = "sample_meta.json"
    file1 = "metadata_file1.json"
    file2 = "metadata_file2.json"
    output_file = "merged_metadata.json"
    
    
    # Compare and append
    compare_and_append(sample_metadata, file1, output_file)
    compare_and_append(sample_metadata, file2, output_file)
    
    # Remove key
    key_to_remove = "system2"
    # remove_key(output_file, key_to_remove, output_file)




# file1 = "metadata_file1.json"
# file2 = "metadata_file2.json"
# output_file = "merged_metadata.json"