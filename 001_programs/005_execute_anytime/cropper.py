import cv2
import numpy as np
from PIL import Image, ImageOps  # ImageOpsを追加

# 元画像解像度は横9248 縦6936

def align_crop_resize(reference_path, target_path, output_path, crop_ratio=0.2):
    # --- 1. 元画像のICCプロファイルを取得 ---
    try:
        with Image.open(target_path) as tmp_img:
            icc_profile = tmp_img.info.get("icc_profile")
    except Exception as e:
        print(f"ICCプロファイルの取得に失敗しました: {e}")
        icc_profile = None

    # --- 2. OpenCVによる画像処理（位置合わせ） ---
    ref_img = cv2.imread(reference_path)
    tgt_img = cv2.imread(target_path)
    
    if ref_img is None or tgt_img is None:
        print("画像の読み込みに失敗しました。")
        return

    ref_gray = cv2.cvtColor(ref_img, cv2.COLOR_BGR2GRAY)
    tgt_gray = cv2.cvtColor(tgt_img, cv2.COLOR_BGR2GRAY)

    orb = cv2.ORB_create(5000)
    kp1, des1 = orb.detectAndCompute(ref_gray, None)
    kp2, des2 = orb.detectAndCompute(tgt_gray, None)

    bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
    matches = sorted(bf.match(des1, des2), key=lambda x: x.distance)

    src_pts = np.float32([kp1[m.queryIdx].pt for m in matches]).reshape(-1, 1, 2)
    dst_pts = np.float32([kp2[m.trainIdx].pt for m in matches]).reshape(-1, 1, 2)

    matrix, mask = cv2.estimateAffinePartial2D(dst_pts, src_pts)

    h, w, c = ref_img.shape
    aligned_img = cv2.warpAffine(tgt_img, matrix, (w, h))

    # --- 3. トリミング処理 ---
    # 周辺の余白カット (crop_ratioに基づく)
    margin_h = int(h * (crop_ratio / 2))
    margin_w = int(w * (crop_ratio / 2))
    cropped_img = aligned_img[margin_h:h-margin_h, margin_w:w-margin_w]

    # 追加要件：下から2590ピクセル削る
    # (画像の高さが2590pxより大きい場合のみ実行)
    if cropped_img.shape[0] > 2590:
        cropped_img = cropped_img[:-2590, :]
    else:
        print("警告: 画像の高さが2590px以下のため、下部カットをスキップしました。")

    # --- 4. リサイズと保存（Pillowを使用） ---
    # OpenCV (BGR) から Pillow (RGB) へ変換
    cropped_rgb = cv2.cvtColor(cropped_img, cv2.COLOR_BGR2RGB)
    final_pil = Image.fromarray(cropped_rgb)

    # アスペクト比を維持したまま1500x600にリサイズ
    # (ImageOps.fitは、ターゲットの比率に合わせて中央を抜き出し、リサイズします)
    target_size = (1500, 600)
    final_resized = ImageOps.fit(final_pil, target_size, Image.Resampling.LANCZOS)

    # 保存 (icc_profileを指定)
    if icc_profile:
        final_resized.save(output_path, "PNG", icc_profile=icc_profile)
    else:
        final_resized.save(output_path, "PNG")

    print(f"処理が完了しました: {output_path}")

# 実行
align_crop_resize(
    'standard.jpg', 
    'IMG20260103170205.jpg', 
    'IMG20260103170205.png'
)