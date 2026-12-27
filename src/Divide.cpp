// Envelope-driven split-band optical tremolo | GreasyCratez
// Input -> stereo engine -> gain and soft ceiling -> smoothed true dry bypass.
// Parameter numbers match the comments in the constructor. Last eight are BENT.
#include "mpc_plugin.h"
#include "gc_preset_report.h"
#include "dsp/delay_line.h"
#include <cmath>
#include <algorithm>

namespace {
float limit(float x,float a=0,float b=1){return std::max(a,std::min(b,x));}
float blend(float a,float b,float t){return a+(b-a)*t;}
float wrap(float x){return x-std::floor(x);}
float sat(float x){return x/std::sqrt(1+x*x);}
float ceiling(float x){
    float a=std::abs(x);
    return a<.79f ? x : std::copysign(.79f+.155f*sat((a-.79f)/.155f),x);
}
float sine(float x){ // smooth bipolar parabolic oscillator
    float y=1-4*std::abs(wrap(x)-.5f);
    return y*(1.5f-.5f*y*y);
}
struct Lane {
    float phase=0, random=0, lp=0, tone=0, dc=0, mod=0, slow=0, mem=0, aux=0;
    unsigned rng=4711;
    void tick(float step){
        phase+=step;
        if(phase>=1){
            phase-=1;
            rng=1664525u*rng+1013904223u;
            random=float(rng>>8)/8388608-1;
        }
    }
};
}
class Divide : public mpc::Plugin {
    static constexpr int N=20, B=N-8;
    float sr=44100, p[N]{}, env=0, drift=0;
    bool fresh=true;
    Lane lane[2];

    static mpc::PluginInfo makeInfo(){
        mpc::PluginInfo info;
        info.name="Divide";
        info.vendor="GreasyCratez";
        info.uniqueId=MPC_FOURCC('G','x','D','P');
        info.version=2000;
        info.isInstrument=false;
        info.numInputs=info.numOutputs=2;
        info.tailSamples=4410;
        return info;
    }
public:
    Divide():mpc::Plugin(makeInfo()){
        addParam(mpc::floatParam("level", "Level", -48, 12, 0, "dB", 0)); // 0
        addParam(mpc::logParam("rate", "Rate", 0.1, 10, 2, "Hz", 2)); // 1
        addParam(mpc::floatParam("depth", "Depth", 0, 100, 53, "%", 0)); // 2
        addParam(mpc::floatParam("tone", "Tone", 0, 100, 50, "%", 0)); // 3
        addParam(mpc::floatParam("symmetry", "Symmetry", 5, 95, 50, "%", 0)); // 4
        addParam(mpc::choiceParam("shape", "Shape", {"Saw", "Rev Saw", "Square", "Triangle", "Sine", "Hyper", "Rev Hyper", "Random"}, 4)); // 5
        addParam(mpc::choiceParam("mode", "Mode", {"Volume", "Harmonic", "Bass", "Treble"}, 1)); // 6
        addParam(mpc::choiceParam("multiply", "Multiply", {"x1", "x2", "x4"}, 0)); // 7
        addParam(mpc::floatParam("sense", "Sense", 0, 100, 36, "%", 0)); // 8
        addParam(mpc::choiceParam("envelope", "Envelope", {"Slower", "Off", "Faster"}, 1)); // 9
        addParam(mpc::choiceParam("clock", "Clock", {"Free", "MPC"}, 0)); // 10
        addParam(mpc::boolParam("active", "Active", true)); // 11
        addParam(mpc::floatParam("split", "Split", 0, 100, 0, "%", 0)); // 12
        addParam(mpc::floatParam("sag", "Sag", 0, 100, 0, "%", 0)); // 13
        addParam(mpc::floatParam("chase", "Chase", 0, 100, 0, "%", 0)); // 14
        addParam(mpc::floatParam("steps", "Steps", 0, 100, 0, "%", 0)); // 15
        addParam(mpc::floatParam("bleed", "Bleed", 0, 100, 0, "%", 0)); // 16
        addParam(mpc::floatParam("bias", "Bias", 0, 100, 0, "%", 0)); // 17
        addParam(mpc::choiceParam("lamp", "Lamp", {"Stock", "Mirror", "Offset"}, 0)); // 18
        addParam(mpc::boolParam("bend", "Bend", false)); // 19
        addProgram("Init", {0, 2, 53, 50, 50, 4, 1, 0, 36, 1, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0});
        addProgram("Silhouette", {0.0f, 2.0f, 53.0f, 50.0f, 50.0f, 4.0f, 1.0f, 0.0f, 36.0f, 1.0f, 0.0f, 1.0f, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f});
        addProgram("Torch Song", {0.0f, 4.3f, 45.0f, 50.0f, 50.0f, 4.0f, 0.0f, 0.0f, 36.0f, 1.0f, 0.0f, 1.0f, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f});
        addProgram("Broken Meter", {0.0f, 5.0f, 80.0f, 50.0f, 50.0f, 7.0f, 2.0f, 0.0f, 60.0f, 2.0f, 0.0f, 1.0f, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f});
        addProgram("High Wire", {-1.6f, 6.0f, 90.0f, 50.0f, 50.0f, 5.0f, 3.0f, 0.0f, 36.0f, 0.0f, 0.0f, 1.0f, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f});
        addProgram("Grid Cut", {0.0f, 2.0f, 82.0f, 50.0f, 58.0f, 2.0f, 0.0f, 1.0f, 36.0f, 1.0f, 1.0f, 1.0f, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f});
        addProgram("Slow Breathing", {0, 0.6, 70, 50, 50, 4, 0, 0, 36, 1, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0});
        addProgram("Sunday Harmonic", {0, 3.2, 60, 45, 50, 4, 1, 0, 36, 1, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0});
        addProgram("Brown Amp Pulse", {0, 4.5, 48, 36, 50, 3, 0, 0, 36, 1, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0});
        addProgram("Choppy Square", {0, 6, 92, 50, 50, 2, 0, 0, 36, 1, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0});
        addProgram("Stutter Clock", {0, 2, 100, 50, 35, 2, 1, 2, 36, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0});
        addProgram("Beat Swell", {0, 2, 75, 50, 50, 0, 1, 0, 36, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0});
        addProgram("Reverse Ramp", {0, 2.5, 80, 50, 50, 1, 0, 0, 36, 1, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0});
        addProgram("Low Heave", {0, 1.4, 85, 30, 50, 4, 2, 0, 36, 1, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0});
        addProgram("Treble Flicker", {0, 7.5, 70, 70, 50, 3, 3, 0, 36, 1, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0});
        addProgram("Lazy Hyper", {0, 1.1, 78, 50, 50, 5, 1, 0, 36, 1, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0});
        addProgram("Dice Roll", {0, 5.5, 66, 50, 50, 7, 1, 0, 36, 1, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0});
        addProgram("Play Harder Faster", {0, 3, 72, 50, 50, 4, 1, 0, 80, 2, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0});
        addProgram("Play Harder Slower", {0, 6.5, 68, 50, 50, 4, 1, 0, 75, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0});
        addProgram("Bent: Sagging Lamps", {0, 2.6, 80, 50, 50, 4, 1, 0, 36, 1, 0, 1, 45, 65, 0, 0, 0, 0, 0, 1});
        addProgram("Bent: Circling Steps", {0, 3.4, 85, 50, 50, 4, 1, 0, 36, 1, 0, 1, 0, 0, 70, 60, 0, 30, 2, 1});
    }
    void prepare(double rate,int) override{
        sr=limit(float(rate),8000,384000);
        
        reset();
    }
    void reset() override{

        lane[0]=lane[1]=Lane{};
        lane[1].rng=37201;
        env=drift=0;
        fresh=true;
    }
    void process(mpc::ProcessContext& ctx) override{
        float target[N];
        for(int k=0;k<N;++k)target[k]=get(k);
        target[0]=std::pow(10.f,target[0]*.05f);
        if(fresh)std::copy(target,target+N,p);
        const float bpm=ctx.transport.tempoValid?limit(float(ctx.transport.bpm),20,400):120;
        const float smooth=180/sr;
        for(int i=0;i<ctx.numFrames;++i){
            for(int k=0;k<N;++k)p[k]+=smooth*(target[k]-p[k]);
            float x[2]{},out[2]{};
            for(int c=0;c<2;++c){
                int ch=ctx.numInputs==1?0:c;
                if(ctx.inputs && ctx.numInputs>ch && ctx.inputs[ch]){
                    float sample=ctx.inputs[ch][i];
                    if(std::isfinite(sample))x[c]=limit(sample,-8,8);
                }
            }
            const float on=p[11];
            float b[6];
            for(int k=0;k<6;++k)b[k]=p[B+k]*.01f*p[N-1];
            const int alt=target[N-1]>.5f?int(target[N-2]+.5f):0;
            drift=wrap(drift+.31f/sr);
            // Linked detector drives LFO speed. Skew phase before shaping it.
            float peak=std::max(std::abs(x[0]),std::abs(x[1]));
            env+=(peak-env)*(peak>env?230:7)/sr;
            float move=limit(env*p[8]*.09f);
            float factor=1+limit(p[7])+2*limit(p[7]-1);
            float speed=blend(p[1],bpm/60,p[10])*factor;
            speed*=1+move*(p[9]-1)*(p[9]<1?.92f:2.f);
            lane[0].tick(speed/sr);
            for(int c=0;c<2;++c){
                auto& s=lane[c];
                float phase=wrap(lane[0].phase+c*(.5f*b[2]+(alt==2?.25f:0)));
                float sym=.01f*p[4];
                float u=phase<sym?.5f*phase/sym:.5f+.5f*(phase-sym)/(1-sym);
                float tri=1-std::abs(2*u-1);
                float v=0;
                switch(int(target[5]+.5f)){
                    case 0:v=u;break;
                    case 1:v=1-u;break;
                    case 2:v=u<.5f?1:0;break;
                    case 3:v=tri;break;
                    case 4:v=.5f+.5f*sine(u);break;
                    case 5:v=tri*tri*tri;break;
                    case 6:v=1-(1-tri)*(1-tri)*(1-tri);break;
                    default:v=.5f+.5f*lane[0].random;
                }
                if(alt==1)v=1-v;
                v=blend(v,std::round(4*v)*.25f,b[3]);
                v=limit(v+.45f*b[5]);
                // Fast illumination and slower optical recovery.
                s.mod+=(v-s.mod)*(v>s.mod?750:285)/(sr*(1+14*b[1]));
                float depth=.01f*p[2];
                float a=1-depth*s.mod, h=1-depth*(1-s.mod);
                float bass=blend(a,1,limit(p[6]-2));
                float high=blend(blend(a,h,limit(p[6])),1,limit(p[6]-1));
                high=blend(high,a,limit(p[6]-2));
                high=blend(high,bass,b[4]);
                float g=(2250+12000*b[0])/sr;
                float diff=(x[c]-s.lp)*g/(1+g);
                float low=s.lp+diff;
                s.lp+=2*diff;
                float tilt=(p[3]-50)*.018f;
                out[c]=(low*bass*(1-tilt)+(x[c]-low)*high*(1+tilt))*(1+.34f*depth);
            }

            for(int c=0;c<std::min(2,ctx.numOutputs);++c)
                if(ctx.outputs && ctx.outputs[c])ctx.outputs[c][i]=blend(x[c],ceiling(p[0]*out[c]),on);
            fresh=false;
        }
    }
};
GC_PLUGIN_ENTRY(Divide)
