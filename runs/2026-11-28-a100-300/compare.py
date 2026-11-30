from pathlib import Path
import json
import math
import mujoco
import numpy as np
import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont

root=Path("/home/students/user/myf/OpenMicroDuck-Lab")
catalog=root/"gallery/catalog"
folders=[next(catalog.glob("*smoke_a100*-4-*")),next(catalog.glob("*1024x300*-299-*")),catalog/"official-walk-m9999"]
tracks=[np.load(p/"episode-1.npy") for p in folders]
labels=["5 updates", "300 updates", "JoyandAI / m9999"]
assert all(np.allclose(q[0],tracks[0][0]) for q in tracks)
model=mujoco.MjModel.from_binary_path(str(root/"replay-smoke/scene.mjb"))
model.vis.global_.offwidth=480
model.vis.global_.offheight=352
data=mujoco.MjData(model)
camera=mujoco.MjvCamera()
camera.distance=.66
camera.elevation=-12
w,x,y,z=tracks[0][0,3:7]
camera.azimuth=70+math.degrees(math.atan2(2*(w*z+x*y),1-2*(y*y+z*z)))
font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",19)
writer=imageio_ffmpeg.write_frames(str(root/"walk300/compare.mp4"),(1440,352),fps=25,codec="libx264",output_params=["-movflags","+faststart"])
writer.send(None)
with mujoco.Renderer(model,height=352,width=480) as renderer:
    for speed in (1,.5):
        for step in range(round(4*25/speed)+1):
            trial_t=step*speed/25
            canvas=Image.new("RGB",(1440,352))
            for panel,q in enumerate(tracks):
                idx=min(len(q)-1,round(trial_t*50))
                data.qpos[:]=q[idx]
                mujoco.mj_forward(model,data)
                camera.lookat[:]=[*q[idx,:2],.12]
                renderer.update_scene(data,camera=camera)
                img=Image.fromarray(renderer.render())
                draw=ImageDraw.Draw(img)
                draw.rectangle((0,0,480,32), fill=(18,26,34))
                draw.text((10,5),labels[panel],font=font,fill="white")
                draw.text((406,5),f"{speed:g}x",font=font,fill="white")
                frozen=idx==len(q)-1 and json.loads((folders[panel]/"results.json").read_text())[0]["end"]==["fell_over"]
                draw.text((10,321),f"{idx/50:.2f} s"+("   FALL / held" if frozen else ""),font=font,fill="white",stroke_width=2,stroke_fill="black")
                canvas.paste(img,(480*panel,0))
            writer.send(np.asarray(canvas))
writer.close()
