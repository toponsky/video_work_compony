import json, pathlib
V3=pathlib.Path('/Users/yimingliu/视频翻拍公司/research/rd/trials/manju-30s-v3')
spec={"slug":"20261211-manju-30s-v3","title":"穿越复仇·30秒漫剧样片 v3（端帧大差 + 后期运镜）","type":"manju","native_audio":False,
 "note":"drama-skill 分镜口径：每镜首尾端点姿态大差；H3 不写运镜（后期 ffmpeg 做）；台词配 VoxCPM。",
 "shots":[
  {"dur":5.667,"h3_prompt":(
   "integrated_multimodal_description: Single continuous take, high angle above a misty night cliff outside a palace wall, camera "
   "locked and slowly drifting down, cold blue moonlight, distant lit palace roofs and one warm lantern far below. A young Chinese "
   "noble girl in a torn white-and-pale-cyan hanfu stands at the very edge with her wrists bound behind her back, body arched "
   "backward as if just shoved; she twists her head up toward the camera, eyes wide with shock and defiance, hair and sleeves "
   "whipping; the next instant she is shoved off the edge and falls away from the cliff, face turning up toward the camera, eyes "
   "closing, hair and wide sleeves fanning upward as mist rushes past. No speech, no on-screen text.\n"
   "overall_soundscape: rushing wind, distant palace bell, fabric snapping, a low ominous drone.\n"
   "non_diegetic_music: none."),"seed":20261221},
  {"dur":12.75,"h3_prompt":(
   "integrated_multimodal_description: One long continuous take, no cuts, inside an ancient boudoir in the morning: carved wooden "
   "bed with layered gauze curtains, bronze mirror and dressing table, sunlight through paper lattice, dust motes. The girl in the "
   "torn white-and-pale-cyan hanfu lies on her side on the bed, eyes closed, one hand hanging off the edge; then her eyes snap "
   "open, she pushes herself up, swings her legs off the bed, stands and walks three slow deliberate steps to the bronze mirror "
   "while the camera follows behind her shoulder; she presses one fingertip against the mirror surface, lifts her chin, and her "
   "lips curl into a cold thin smile, eyes half-lidded and sharp. Camera ends close on her reflection. No speech, no on-screen "
   "text.\n"
   "overall_soundscape: birdsong outside, silk rustle, bare feet on wooden floor, a soft bronze ring, her breathing steadying.\n"
   "non_diegetic_music: none."),"seed":20261222},
  {"dur":11.333,"h3_prompt":(
   "integrated_multimodal_description: One continuous take, no cuts, in a richly detailed courtyard at dusk with red lacquered "
   "pillars and hanging red lanterns. The girl kneels on one knee in the center of the stone floor, a long sword point-down into "
   "the stone in front of her, both hands on the pommel, head bowed, hair veiling her face; she slowly lifts her head, rises to her "
   "full height, draws the sword up and holds it horizontally at her side, then turns her head to look straight into the camera, "
   "chin lifted, eyes burning cold and unforgiving, as a rising wind of pale-blue energy lifts her sleeves and hair and swirls dust "
   "and dry leaves around her boots. At 00:07.500 she says in a low, cold, restrained young female voice, almost a whisper (S1): "
   "<d>[Chinese] 这一世，我回来了。</d> Camera slowly pushes in and holds on her face. No on-screen text.\n"
   "overall_soundscape: wind through the courtyard, lanterns creaking, leaves scraping stone, a distant bell, then a low energy hum.\n"
   "non_diegetic_music: none."),"seed":20261223}]}
(V3/'spec.json').write_text(json.dumps(spec,ensure_ascii=False,indent=1),encoding='utf-8')
print('v3 spec written: 3 shots, total',sum(s['dur'] for s in spec['shots']))
