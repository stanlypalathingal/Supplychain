# this is the metadata engine that is used to gather the metadata from the metadata file
# it has the folowing functions:
    # 1. check_variable_in_metadata = it is used to check the variable in the metadata
    # 2. construct_query = it is used to construct the query using the metadata
    # 3. remove_empty_values = it is used to remove the empty values from the query
    # 4. remove_duplicates = it is used to remove the duplicate system name


# it is used to check the variable in the metadata
# it has two inputs
    # 1. input_query = user input
    # 2. metadata = metadata
# it is called from the send_query function
def check_variable_in_metadata(input_query, metadata):
    found_in_systems = []
    for system_name, system_data in metadata.items():
        # print("\n\n", system_name)
        # print("system_data  ", system_data)
        for column_data in system_data["columns"]:
            column_name = column_data["name"]
            if column_name in input_query:
                primary_key = column_name in system_data["primary_keys"]
                foreign_key = column_name in system_data["foreign_keys"]
                found_in_systems.append((system_name, primary_key, foreign_key))
                # print("column_name: ", column_name)
    # print("found_in_systems  ", found_in_systems)
    return found_in_systems

# it is used to construct the query using the metadata
# it has two inputs
    # 1. system_metadata = metadata of the system
    # 2. user_input = user input
# it is called from the prepare_for_publish function
def construct_query(system_metadata, user_input):
    # query_template = {}
    query_template = system_metadata["query_structure"]
    # print("query_template  ",query_template)
    query = {}
    for key, value in user_input.items():
        # print("key and value  ",key, value)
        if key in query_template:
            if isinstance(query_template[key], dict):
                # print("template  ", query_template[key])
                if "operator" in query_template[key]:
                    query_template[key]["value"] = value
                    # print("value  1 ", value)
                else:
                    # print("value  2 ", value)
                    # query_template[key]["$gte"] = datetime.strptime(value, "%d/%m/%Y").isoformat()
                    # query_template[key]["$lte"] = datetime.strptime(value, "%d/%m/%Y").isoformat()
                    query_template[key]["$gte"] = value[0]
                    query_template[key]["$lte"] = value[1]
            else:
                query_template[key] = value
    return query_template

# it is used to remove the empty values from the query
# it has one input
    # 1. data = it is the query
#  it is called from the prepare_for_publish function
def remove_empty_values(data):
    keys_to_remove = []
    for key, value in data.items():
        if isinstance(value, dict):
            remove_empty_values(value)
            if not any(value.values()):
                keys_to_remove.append(key)
        elif value == "":
            keys_to_remove.append(key)

    for key in keys_to_remove:
        del data[key]

# the function is used to remove the duplicate system name
# it has one input
    # 1. data = it is the list of system name
#  it is called from the send_query function
def remove_duplicates(data):
    systems = {}
    for system, condition1, condition2 in data:
        if system not in systems:
            systems[system] = (condition1, condition2)
        elif (condition1, condition2) == (True, False):
            systems[system] = (True, False)
        elif (condition1, condition2) == (False, True):
            systems[system] = (False, True)
    
    filtered_data = [(system, condition1, condition2) for system, (condition1, condition2) in systems.items()]
    return filtered_data