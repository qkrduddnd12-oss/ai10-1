import xml.etree.ElementTree as ET

def get_sql(query_id):
    tree = ET.parse('drug/sql_mapper.xml')
    root = tree.getroot()
    for query in root.findall('query'):
        if query.get('id') == query_id:
            return query.text.strip()
    return None