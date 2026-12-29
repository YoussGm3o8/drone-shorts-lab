# runs in the kit's folder before the grapes are drawn: the softer sky
[ -f tex/clouds_soft.png ] || $PY -c "import cv2; cv2.imwrite('tex/clouds_soft.png',cv2.GaussianBlur(cv2.imread('tex/clouds_golden.png',-1),(0,0),5.5))"
