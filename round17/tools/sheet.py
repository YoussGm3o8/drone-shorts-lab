import sys; from PIL import Image
o, *f = sys.argv[1:]; ims = [Image.open(x).convert('RGB').resize((480, 853)) for x in f]; c = min(5, len(ims)); r = (len(ims)+c-1)//c; s = Image.new('RGB', (480*c, 853*r)); [s.paste(m, (480*(i % c), 853*(i//c))) for i, m in enumerate(ims)]; s.save(o, quality=90)
