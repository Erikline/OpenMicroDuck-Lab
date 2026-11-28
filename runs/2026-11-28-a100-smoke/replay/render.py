import json, math
from pathlib import Path
import imageio_ffmpeg as ff
import mujoco
import numpy as np
from PIL import Image, ImageDraw, ImageFont

d=Path(__file__).resolve().parent
model=mujoco.MjModel.from_binary_path(str(d/"scene.mjb"))
model.vis.global_.offwidth,model.vis.global_.offheight=960,576
data=mujoco.MjData(model)
cam=mujoco.MjvCamera()
cam.type=mujoco.mjtCamera.mjCAMERA_FREE
cam.distance=.69
cam.elevation=-13
font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",19)
results=json.loads((d/"results.json").read_text())
writer=ff.write_frames(str(d/"openmd-smoke.mp4"),(960,576),fps=25,codec="libx264",output_params=["-pix_fmt","yuv420p","-movflags","+faststart"])
writer.send(None)
with mujoco.Renderer(model,height=576,width=960) as renderer:
    for row in results:
        q=np.load(d/f"episode-{row['episode']}.npy")
        cam.lookat[:]=[*q[0,:2],.13]
        w,x,y,z=q[0,3:7]
        yaw=math.degrees(math.atan2(2*(w*z+x*y),1-2*(y*y+z*z)))
        cam.azimuth=yaw+70
        for speed in (1.,.25):
            total=math.ceil(row["seconds"]*25/speed)
            for n in range(total+1):
                i=min(round(n*2*speed),len(q)-1)
                data.qpos[:]=q[i]
                mujoco.mj_forward(model,data)
                renderer.update_scene(data,camera=cam)
                img=Image.fromarray(renderer.render())
                draw=ImageDraw.Draw(img)
                draw.rectangle((0,0,960,37),fill=(23,29,35))
                draw.text((13,7),f"OpenMD   /   PPO 5   /   trial {row['episode']} of 3",font=font,fill="white")
                draw.text((630,7),f"forward 0.20 m/s    |    {speed:g}x",font=font,fill="white")
                label=f"t = {i*.02:.2f} s"
                if n==total:
                    label+="     "+", ".join(row["end"])
                draw.rectangle((10,535,340,567),fill=(23,29,35))
                draw.text((19,540),label,font=font,fill="white")
                pixels=np.asarray(img)
                writer.send(pixels)
                if n==total:
                    for _ in range(15): writer.send(pixels)
                if row["episode"]==1 and i==0: img.save(d/"preview.jpg")
writer.close()
