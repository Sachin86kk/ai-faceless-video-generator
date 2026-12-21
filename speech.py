"""eSpeak speech + phoneme event timing. Run in isolated subprocess."""
import ctypes as C
from ctypes.util import find_library
import json, sys, wave

class ID(C.Union):
    _fields_=[("number",C.c_int),("name",C.c_char_p),("string",C.c_char*8)]
class Event(C.Structure):
    _fields_=[("type",C.c_int),("uid",C.c_uint),("text_position",C.c_int),("length",C.c_int),
              ("audio_position",C.c_int),("sample",C.c_int),("user_data",C.c_void_p),("id",ID)]
Callback=C.CFUNCTYPE(C.c_int,C.POINTER(C.c_short),C.c_int,C.POINTER(Event))

def synthesize(text,voice,speed,wavfile,eventfile):
    lib=C.CDLL(find_library("espeak-ng") or find_library("espeak") or "libespeak-ng.so.1")
    lib.espeak_Initialize.argtypes=[C.c_int,C.c_int,C.c_char_p,C.c_int]
    rate=lib.espeak_Initialize(2,0,None,0x8003)
    if rate<=0: raise RuntimeError("Speech library initialization failed")
    chunks=[]; events=[]
    @Callback
    def callback(samples,count,ptr):
        if samples and count>0: chunks.append(C.string_at(samples,count*2))
        if ptr:
            i=0
            while ptr[i].type:
                event=ptr[i]
                if event.type==7:
                    events.append([max(0,event.audio_position)/1000,event.id.string.decode("utf-8","replace")])
                i+=1
        return 0
    lib.espeak_SetSynthCallback.argtypes=[Callback]
    lib.espeak_SetSynthCallback(callback)
    lib.espeak_SetVoiceByName.argtypes=[C.c_char_p]
    if lib.espeak_SetVoiceByName(voice.encode())!=0: raise RuntimeError("Voice unavailable")
    lib.espeak_SetParameter.argtypes=[C.c_int,C.c_int,C.c_int]
    lib.espeak_SetParameter(1,speed,0)
    lib.espeak_SetParameter(3,46,0)
    lib.espeak_SetParameter(4,42,0)
    lib.espeak_SetParameter(7,3,0)
    lib.espeak_Synth.argtypes=[C.c_void_p,C.c_size_t,C.c_uint,C.c_int,C.c_uint,C.c_uint,C.c_void_p,C.c_void_p]
    buf=C.create_string_buffer(text.encode("utf-8"))
    if lib.espeak_Synth(buf,len(buf),0,1,0,1|0x1000,None,None)!=0: raise RuntimeError("Speech failed")
    lib.espeak_Synchronize()
    with wave.open(wavfile,"wb") as f:
        f.setnchannels(1);f.setsampwidth(2);f.setframerate(rate);f.writeframes(b"".join(chunks))
    with open(eventfile,"w",encoding="utf8") as f: json.dump(sorted(events),f,ensure_ascii=False)
    lib.espeak_Terminate()

if __name__=="__main__":
    synthesize(sys.stdin.read(),sys.argv[1],int(sys.argv[2]),sys.argv[3],sys.argv[4])
