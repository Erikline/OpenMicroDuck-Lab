"""Local acknowledgement only. No servo output."""
COMMANDS = {
    '站立':'stand','起身':'stand','站起来':'stand','走路':'walk','坐下':'sit',
    '左脚 踢球':'left','右脚 踢球':'right','拾取':'pick','捡起':'pick',
    '翻滚':'roll','前 滚 翻':'roll','行走 恢复':'recover','跌倒 恢复':'recover',
}
CLIPS = {k.replace(' ',''):v for k,v in COMMANDS.items()}
