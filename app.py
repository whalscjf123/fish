import os
import cv2
import numpy as np
import base64
from flask import Flask, request, jsonify, render_template, send_from_directory

app = Flask(__name__)

# 저장 및 가공 폴더 경로 설정
UPLOAD_FOLDER = 'uploads'       
PROCESSED_FOLDER = 'processed' 

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(PROCESSED_FOLDER, exist_ok=True)

# 메모리 데이터베이스 (물고기 리스트 데이터 관리)
aquarium_db = []

def process_fish_image(input_path, output_path):
    """
    OpenCV를 사용해 그림판의 흰색 배경(250~255 값)을 감지하고 
    그 부분을 투명(Alpha=0)하게 만들어 PNG 파일로 저장합니다.
    """
    img = cv2.imread(input_path)
    if img is None:
        return False
    
    # 1. 그레이스케일 변환
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    
    # 2. 이진화를 통해 흰색 배경 영역 검출 (반전 마스크 생성)
    _, thresh = cv2.threshold(gray, 250, 255, cv2.THRESH_BINARY_INV)
    
    # 3. BGRA 형태로 합쳐서 알파 채널(투명도) 부여
    b, g, r = cv2.split(img)
    rgba = [b, g, r, thresh]  
    dst = cv2.merge(rgba, 4)
    
    # 4. 가공된 물고기 PNG 저장
    cv2.imwrite(output_path, dst)
    return True

# -------------------------------------------------------------
# 1. 태블릿 그림판 연동 API (POST)
# -------------------------------------------------------------
@app.route('/api/upload', methods=['POST'])
def upload_image():
    data = request.json
    if not data or 'image' not in data:
        return jsonify({'error': '이미지 데이터가 없습니다.'}), 400
    
    try:
        # 프론트엔드 캔버스에서 넘어온 Base64 데이터 추출 및 디코딩
        image_data = data['image'].split(',')[1]
        decoded_image = base64.b64decode(image_data)
        
        fish_id = len(aquarium_db) + 1
        raw_filename = f"fish_{fish_id}.png"
        processed_filename = f"processed_fish_{fish_id}.png"
        
        raw_path = os.path.join(UPLOAD_FOLDER, raw_filename)
        processed_path = os.path.join(PROCESSED_FOLDER, processed_filename)
        
        # 원본 이미지 임시 저장
        with open(raw_path, 'wb') as f:
            f.write(decoded_image)
            
        # OpenCV 배경 제거 가공 프로세스 실행
        success = process_fish_image(raw_path, processed_path)
        if not success:
            return jsonify({'error': '이미지 가공에 실패했습니다.'}), 500
            
        # 데이터베이스 등록
        fish_data = {
            'id': fish_id,
            'filename': processed_filename
        }
        aquarium_db.append(fish_data)
        
        return jsonify({'message': '물고기가 수족관으로 출발했습니다!', 'fish': fish_data}), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# -------------------------------------------------------------
# 2. 아쿠아리움 데이터 연동 및 이미지 서빙 API
# -------------------------------------------------------------
@app.route('/api/fishes', methods=['GET'])
def get_fishes():
    return jsonify(aquarium_db)

@app.route('/processed/<filename>')
def serve_processed_image(filename):
    return send_from_directory(PROCESSED_FOLDER, filename)

# -------------------------------------------------------------
# 3. 웹 브라우저 화면 라우팅
# -------------------------------------------------------------
@app.route('/draw')
def draw_page():
    # 태블릿 그림판 페이지
    return render_template('tablet.html')

@app.route('/aquarium')
def aquarium_page():
    # 대형 스크린 아쿠아리움 페이지
    return render_template('aquarium.html')

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
    