from flask import Flask, request, send_file, render_template_string
from flask_cors import CORS
from rembg import remove
from PIL import Image
import io

app = Flask(__name__)
CORS(app) # 允許跨來源資源共用

# 簡單的前端 HTML 模板，直接寫在後端方便你單一檔案執行
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="zh-TW">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>AI 自動去背機器人</title>
    <script src="https://cdn.jsdelivr.net/npm/@tailwindcss/browser@4"></script>
</head>
<body class="bg-gray-50 min-h-screen flex flex-col items-center justify-center p-6">

    <div class="bg-white p-8 rounded-2xl shadow-xl max-w-md w-full text-center">
        <h1 class="text-2xl font-bold text-gray-800 mb-2">📸 AI 網頁去背機器人</h1>
        <p class="text-gray-500 text-sm mb-6">上傳 JPEG 或 PNG 圖片，一鍵完美去背</p>

        <div class="border-2 border-dashed border-gray-300 rounded-xl p-6 hover:border-blue-500 transition cursor-pointer mb-4" onclick="document.getElementById('fileInput').click()">
            <input type="file" id="fileInput" accept="image/*" class="hidden" onchange="handleFile(this)">
            <p class="text-gray-600 text-sm" id="uploadText">點擊或拖曳圖片至此處</p>
            <img id="preview" class="hidden max-h-48 mx-auto mt-4 rounded shadow" />
        </div>

        <button id="submitBtn" onclick="uploadImage()" disabled class="w-full bg-blue-500 text-white py-3 rounded-lg font-semibold hover:bg-blue-600 transition disabled:bg-gray-300 disabled:cursor-not-allowed">
            開始去背 ✨
        </button>

        <div id="resultContainer" class="hidden mt-6 pt-6 border-t border-gray-100">
            <h3 class="text-sm font-semibold text-gray-700 mb-3">去背結果：</h3>
            <img id="resultImage" class="max-h-48 mx-auto rounded shadow mb-4 bg-[url('data:image/svg+xml;utf8,<svg xmlns=%22http://www.w3.org/2000/svg%22 width=%2220%22 height=%2220%22><rect width=%2210%22 height=%2210%22 fill=%22%23eee%22/><rect x=%2210%22 y=%2210%22 width=%2210%22 height=%2210%22 fill=%22%23eee%22/></svg>')] bg-repeat" />
            <a id="downloadBtn" download="nobg.png" class="inline-block bg-green-500 text-white px-6 py-2 rounded-lg font-medium hover:bg-green-600 transition">
                下載 PNG 圖片
            </a>
        </div>
    </div>

    <script>
        let selectedFile = null;

        function handleFile(input) {
            if (input.files && input.files[0]) {
                selectedFile = input.files[0];
                document.getElementById('uploadText').innerText = selectedFile.name;
                
                // 顯示預覽圖
                const reader = new FileReader();
                reader.onload = function(e) {
                    const preview = document.getElementById('preview');
                    preview.src = e.target.result;
                    preview.classList.remove('hidden');
                }
                reader.readAsDataURL(selectedFile);
                document.getElementById('submitBtn').disabled = false;
            }
        }

        async function uploadImage() {
            if (!selectedFile) return;

            const submitBtn = document.getElementById('submitBtn');
            submitBtn.innerText = "正在去背中，請稍候...";
            submitBtn.disabled = true;

            const formData = new FormData();
            formData.append('image', selectedFile);

            try {
                const response = await fetch('/remove-bg', {
                    method: 'POST',
                    body: formData
                });

                if (!response.ok) throw new Error('去背失敗');

                const blob = await response.blob();
                const imageUrl = URL.createObjectURL(blob);

                // 顯示結果
                document.getElementById('resultImage').src = imageUrl;
                document.getElementById('downloadBtn').href = imageUrl;
                document.getElementById('resultContainer').classList.remove('hidden');
            } catch (error) {
                alert("發生錯誤：" + error.message);
            } finally {
                submitBtn.innerText = "開始去背 ✨";
                submitBtn.disabled = false;
            }
        }
    </script>
</body>
</html>
"""

@app.route('/')
def home():
    return render_template_string(HTML_TEMPLATE)

@app.route('/remove-bg', methods=['POST'])
def remove_background():
    if 'image' not in request.files:
        return "沒有提供圖片", 400
    
    file = request.files['image']
    input_image = Image.open(file.stream)
    
    # 【防護一】如果圖片寬度大於 1200 像素，自動等比例縮小，防止 Render 記憶體爆掉
    max_size = 1200
    if input_image.width > max_size or input_image.height > max_size:
        input_image.thumbnail((max_size, max_size), Image.Resampling.LANCZOS)
    
    # 如果圖片包含透明通道(RGBA)，轉換為 RGB 確保相容性
    if input_image.mode == 'RGBA':
        input_image = input_image.convert('RGB')
        
    try:
        from rembg import new_session
        # 【防護二】指定使用 'u2netp' 模型（這是一個極輕量化的模型，體育只有 4MB，下載極快且省記憶體）
        session = new_session("u2netp")
        output_image = remove(input_image, session=session)
        
        # 將結果存入記憶體中並回傳
        img_io = io.BytesIO()
        output_image.save(img_io, 'PNG')
        img_io.seek(0)
        return send_file(img_io, mimetype='image/png')
        
    except Exception as e:
        print(f"去背發生錯誤詳細紀錄: {str(e)}")
        return f"後端處理失敗: {str(e)}", 500

if __name__ == '__main__':
    import os
    port = int(os.environ.get("PORT", 5000))
    app.run(host='0.0.0.0', port=port)