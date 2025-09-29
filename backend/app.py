from flask import Flask, request, jsonify, Response, stream_with_context, send_file
from handle_data.make_prompt import *
from handle_data.data_processing import data_processing
from adversaries.new import generate_adversary_profile
from handle_data.ocr_image import process_image
from caldera_rest_api.create_adversary import create_adversary
import os, json, re, yaml, datetime
app = Flask(__name__)

save_results = {
    'is_cti': False,
    'summary': '', 
    'attack-pattern': '', 
    'adversary_name': '',
    'adversary_description': '',
    'adversary_profile': '',
}


@app.route('/')
def hello_world():
    print(save_results)
    return 'Hello world'

@app.route('/process_data', methods=['POST'])
def process_data():
    output_dir = 'output'
    os.makedirs(output_dir, exist_ok=True)

    if 'file' in request.files:
        file = request.files['file']
        data_type = 'pdf'
        os.makedirs('uploads', exist_ok=True)
        save_path = os.path.join('uploads', file.filename)
        file.save(save_path)
        data_processing(data_type, save_path)
        try:
            os.remove(save_path)
        except Exception:
            pass

        return jsonify({"status": "ok", "source": "pdf"})

    if request.json and 'url' in request.json:
        url = request.json['url']
        data_type = 'url'
        data_processing(data_type, url)
        return jsonify({"status": "ok", "source": "url"})

    return jsonify({"error": "Invalid input"}), 400


@app.route('/table_data', methods=['GET'])
def get_table_data():
    output_dir = 'output'
    os.makedirs(output_dir, exist_ok=True)

    table_data = []

    iocs_path = os.path.join(output_dir, 'iocs.json')
    tables_dir = os.path.join(output_dir, 'tables')

    if os.path.exists(iocs_path):
        try:
            with open(iocs_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                
            realdata = {}
            for key, values in data.items():
                if values:
                   realdata[key] = values if isinstance(values, list) else [values]
                   
            table_data.append({
                "type": "table",
                "data_type": "pdf",
                "content": json.dumps(realdata),
                "message": "Table extracted from the report"
            })
        except json.JSONDecodeError as e:
            print('There was an error decoding the JSON:', e)
    elif os.path.exists(tables_dir):
        for file in os.listdir(tables_dir):
            file_path = os.path.join(tables_dir, file)
            if not file_path.lower().endswith('.json'):
                continue
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                table_data.append({
                    "type": "table",
                    "data_type": "url",
                    "content": json.dumps(data),
                    "message": "Table extracted from the report"
                })
            except json.JSONDecodeError as e:
                print('There was an error decoding the JSON:', e)
                continue

    report_data = {
        "structuredData": {
            "report": table_data
        }
    }
    return jsonify(report_data)


# @app.route('/find_attack_flow', methods=['GET'])
# def find_attack_flow():
#     output_dir = 'output'
#     image_dir = os.path.join(output_dir, 'images')
#     report_images = []

#     if os.path.exists(image_dir):
#         # OCR images and aggregate OCR text
#         images_ocr_path = os.path.join(output_dir, 'images_ocr.txt')
#         # reset previous ocr file
#         try:
#             if os.path.exists(images_ocr_path):
#                 os.remove(images_ocr_path)
#         except Exception:
#             pass

#         for image in os.listdir(image_dir):
#             image_path = os.path.join(image_dir, image)
#             try:
#                 process_image(image_path, output_dir)
#             except Exception as e:
#                 print(f"Error OCR image {image_path}: {e}")

#         # Recognize diagrams from OCR text
#         try:
#             diagram_list_str = regconize_diagrams(images_ocr_path)
#             diagrams = [ln.strip() for ln in diagram_list_str.splitlines() if ln.strip()]
#         except Exception as e:
#             print(f"Error recognizing diagrams: {e}")
#             diagrams = []

#         # Copy recognized diagram images into public for frontend consumption
#         public_dir = 'public'
#         os.makedirs(public_dir, exist_ok=True)
#         for img_name in diagrams:
#             src_path = os.path.join(image_dir, img_name)
#             dst_path = os.path.join(public_dir, img_name)
#             if os.path.exists(src_path):
#                 try:
#                     shutil.copy(src_path, dst_path)
#                     report_images.append({
#                         "type": "image",
#                         "content": f"/{img_name}",
#                         "message": "Attack Flows",
#                     })
#                 except Exception as e:
#                     print(f"Error copying {src_path} to public: {e}")

#     report_data = {
#         "structuredData": {
#             "report": report_images
#         }
#     }
#     return jsonify(report_data)


@app.route('/adversary_attack_pattern', methods=['GET'])
def adversary_attack_pattern():
    if save_results.get("attack-pattern") and "Error connecting to LM Studio" not in save_results.get("attack-pattern"):
        return jsonify({"attackpatterns":{"patterns": save_results.get("attack-pattern")}})
    
    output_dir = 'output'
    cleaned_data = os.path.join(output_dir, 'selected_sentences.txt')
    if not os.path.exists(cleaned_data):
        return jsonify({"error": "selected_sentences.txt not found. Run /process_data first."}), 400
    
    def generate():
        for delta in extract_attack_pattern(cleaned_data):
            if delta:
                save_results["attack-pattern"] += delta
                yield delta
                
    return Response(
        stream_with_context(generate()),
        mimetype='text/plain',
        headers={
            'Cache-Control': 'no-cache',
            'Connection': 'keep-alive',
            'Access-Control-Allow-Origin': '*',
            'Access-Control-Allow-Methods': 'GET',
            'Access-Control-Allow-Headers': 'Content-Type',
        },
    )

@app.route('/generate_adversary_profile', methods=['GET'])
def generate_adversary():
    attack_pattern = save_results.get("attack-pattern")

    try:
        executive_summary = save_results.get('summary').split("**1. Executive Summary**")[1].split("**2. Campaign Overview**")[0].strip()
        raw_name = executive_summary.split(',', maxsplit=1)[0].strip()
        adversary_name = "".join(c if c.isalnum() or c in '-_' else '_' for c in raw_name)
        adversary_description = executive_summary.split('.')[0].strip()
    except Exception as e:
        adversary_name = "adversary_profile"
        adversary_description = "Generated adversary profile from threat intelligence analysis"
        
    save_results['adversary_name'] = adversary_name
    save_results['adversary_description'] = adversary_description

    tids_with_attackpattern = {}
    for line in attack_pattern.splitlines():
        line = line.strip()
        if not line:
            continue
        # Skip metadata lines
        if line.startswith("Confidence:") or line.startswith("Rationale:"):
            continue
        # Strip leading bullet dash
        if line.startswith("-"):
            line = line[1:].strip()
        # Split on en dash or hyphen surrounded by spaces
        if " — " in line:
            parts = line.split(" — ", 2)
        else:
            parts = line.split(" - ", 2)
        if len(parts) != 2:
            continue
        raw_id, raw_name = parts[0].strip(), parts[1].strip()
        # Remove markdown/bold/quotes/backslashes
        technique_id = re.sub(r'[\*`\" ]', '', raw_id)
        technique_name = raw_name.strip().strip('"')
        technique_name = re.sub(r'[\\\"]', '', technique_name).strip()
        if technique_id and technique_name:
            tids_with_attackpattern[technique_id] = technique_name
        
    try:
        profile = generate_adversary_profile(tids_with_attackpattern)
    except Exception as e:
        error_response = jsonify({"error": f"Failed to generate adversary profile: {str(e)}"})
        error_response.headers['Access-Control-Allow-Origin'] = '*'
        error_response.headers['Access-Control-Allow-Methods'] = 'GET'
        error_response.headers['Access-Control-Allow-Headers'] = 'Content-Type'
        return error_response, 500

    report_data = {
        "tags": profile,
        "structuredData": {
            "report": []
        }
    }
    response = jsonify(report_data)
    response.headers['Access-Control-Allow-Origin'] = '*'
    response.headers['Access-Control-Allow-Methods'] = 'GET'
    response.headers['Access-Control-Allow-Headers'] = 'Content-Type'
    return response


@app.route('/download_profile', methods=['POST'])
def download_profile():
    try:
        data = request.get_json()
        atomic_ordering = data.get('atomic_ordering', [])
        
        adversary_profile = "---\n\n"
        
        adversary_name = save_results.get('adversary_name')
        adversary_description = save_results.get('adversary_description')
        profile_data = {
            "name": adversary_name,  
            "description": adversary_description,
            "atomic_ordering": atomic_ordering
        }
        
        adversary_profile += yaml.dump(
            profile_data, 
            sort_keys=False, 
            allow_unicode=True,
            default_flow_style=False,
            width=1000
        )
        
            
        # Tạo file tạm thời để download
        filename = os.path.join('output', f'{adversary_name}.yaml')
        os.makedirs('output', exist_ok=True)
        
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(adversary_profile)
        
        return send_file(
            filename,
            as_attachment=True,
            download_name=adversary_name + '.yaml',
            mimetype="text/plain"
        )
    except Exception as e:
        return jsonify({"error": f"Failed to download profile: {str(e)}"}), 500

@app.route('/adversaries', methods=['POST'])
def adversaries():
    atomic_ordering = request.json['atomic_ordering']

    adversary_profile = {
        "name": save_results.get('adversary_name'),
        "description": save_results.get('adversary_description'),
        "atomic_ordering": atomic_ordering
    }

    status = create_adversary(adversary_profile)
    if status.get("error"):
        return jsonify({"error": status["error"]}), status.get("status_code", 500)
    return jsonify({"message": "Adversary profile created successfully"}), 201

# Streaming summary endpoint for LM Studio
@app.route('/summary_report', methods=['GET'])
def summarize_stream():
    if not save_results.get("is_cti"):
        is_cti, confidence, reasons = check_valid_report(os.path.join('output', 'sentences.txt'))
        debug_data = {
            "is_cti": is_cti,
            "confidence": confidence,
            "reasons": reasons
        }
        print(debug_data)
        save_results["is_cti"] = is_cti
        message = f"The report is not a CTI report.\n- Confidence: {confidence}.\n- Reasons: {reasons}"
        if not is_cti:
            return jsonify({ "summary":{ "summary": message }})
    
    if save_results.get("summary"):
        return jsonify({"summary":{"summary": save_results.get("summary")}})
    
    # Path to the file to summarize (adjust as needed)
    file_path = os.path.join('output', 'sentences.txt')
    if not os.path.exists(file_path):
        return jsonify({'error': 'Summary source file not found'}), 404

    def generate():
        for delta in generate_summary_stream(file_path):
            if delta:
                save_results["summary"] += delta
                yield delta

    return Response(
        stream_with_context(generate()),
        mimetype='text/plain',
        headers={
            'Cache-Control': 'no-cache',
            'Connection': 'keep-alive',
            'Access-Control-Allow-Origin': '*',
            'Access-Control-Allow-Methods': 'GET',
            'Access-Control-Allow-Headers': 'Content-Type',
        },
    )

if __name__ == '__main__':
    app.run(port=5000, debug=True)