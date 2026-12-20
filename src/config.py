"""Moi nguong, hang so, duong dan tap trung o day.

Moi gia tri deu ghi NGUON GOC: do duoc hay phong doan.
Khong xoa cac dong chu thich do - chung la thu phan biet
mot con so co bang chung voi mot con so nghe co ve hop ly.
"""

import cv2

CAM_INDEX = 0

# DO DUOC 2026-12-06 (tools/check_camera.py):
#   DSHOW : AUTO_WB set -> True,  doc lai 0.0   <- tat duoc
#   MSMF  : AUTO_WB set -> False, doc lai -1.0  <- KHONG tat duoc
#   ANY   : AUTO_WB set -> False, doc lai -1.0  <- KHONG tat duoc
BACKEND = cv2.CAP_DSHOW

# DO DUOC 2026-12-06: set(0.25) -> True. Do sang doi theo EXPOSURE
# => che do thu cong co hieu luc. Doc lai ra -1.0 (driver khong cho doc),
#    nen KHONG the xac minh bang cap.get(), chi xac minh bang anh.
AUTO_EXPOSURE_MANUAL = 0.25
AUTO_EXPOSURE_AUTO = 0.75      # de khoi phuc khi can

# DO DUOC 2026-12-06: quet -1 den -8.
#   -1,-2,-3 cho cung ket qua (~12.8) => bao hoa o tran, bi chan boi 30 fps
#   -4 tro xuong toi dan
# Chon -1. Luu y: -1,-2,-3 tuong duong nhau tren may nay.
EXPOSURE = -1

# DO DUOC 2026-12-06: set -> True, doc lai 0.0 (chi tren DSHOW)
AUTO_WB_OFF = 0

# !!! CHUA KIEM CHUNG !!!
# 4500 la gia tri mac dinh lay tu vi du, chua tung thu gia tri nao khac.
# Bang chung cho thay NO SAI: o trang trong snapshot_b160.png do duoc
# S = 97, le ra phai gan 0. Anh dang am vang/cam (den soi dot).
# VIEC CAN LAM: quet WB_TEMPERATURE, chon gia tri lam S cua o trang nho nhat.
WB_TEMPERATURE = 4500

# DO DUOC 2026-12-06: quet 160/192/224/255 tren snapshot_b*.png
#   S trung binh 9 o:  168 / 78 / 76 / 63
#   => cang sang cang bet mau. 160 giu duoc bao hoa tot nhat.
# Luu y: moi do o MOT dieu kien sang (den tran vang, phong toi).
#        Chua biet gia tri nay co dung o dieu kien khac khong.
BRIGHTNESS = 128

# ---------------------------------------------------------------
# Hieu nang
# ---------------------------------------------------------------

# DO DUOC 2026-12-06: fps_loop on dinh o 30.0 => cap.read() chan o 30 fps
TARGET_FPS = 30.0
BUDGET_MS = 1000.0 / TARGET_FPS     # 33.3 ms cho moi khung hinh

FPS_SMOOTH_N = 30

# ---------------------------------------------------------------
# Mau sac
# ---------------------------------------------------------------

COLOR_LABELS = ["W", "Y", "R", "O", "G", "B"]

# DO DUOC 2026-12-06 tren snapshot_b160.png (Hue thang 0-179):
#   do   H = 1      cam  H = 4      <- cach nhau 3, QUA GAN
#   vang H = 16-17  xanh H = 125-128
# => Hue mot minh KHONG tach duoc do voi cam. Can them chieu khac.
#    Tham khao: V cua do = 133, V cua cam = 152 (chenh 19).
