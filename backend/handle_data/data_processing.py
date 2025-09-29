import handle_data.clean_text as clean_text
import handle_data.select_sentences as select_sentences
from handle_data.pdf_data.pdf_handling import pdf_handling
from handle_data.url_data.url_handling import url_handling

def data_processing(data_type, data):
    if data_type == 'url':
        url_handling(data, output_dir='output')
    elif data_type == 'pdf':
        pdf_handling(data, output_dir='output')

    # clean noise data
    clean_text.clean_text('output', 'output/raw_text.txt')
    
    # select important sentences for prompting
    select_sentences.select_sentences('output', 'output/sentences.txt')
    
    