import React, { useState, useRef, useCallback } from 'react';
import { Camera, Upload, ArrowRight, Loader2, RefreshCw, SlidersHorizontal, User, Palette, Ruler } from 'lucide-react';
import Webcam from 'react-webcam';
import axios from 'axios';

const API_BASE = "http://localhost:8000/api";
const ASSET_BASE = "http://localhost:8000";

const steps = ['landing', 'upload', 'preferences', 'processing', 'results', 'tryon'];

function App() {
  const [step, setStep] = useState('landing');
  const [imageFile, setImageFile] = useState(null);
  const [imagePreview, setImagePreview] = useState(null);
  const [preferences, setPreferences] = useState({ gender: 'male', occasion: 'casual' });
  const [hfToken, setHfToken] = useState("");
  const [skinData, setSkinData] = useState(null);
  const [recommendations, setRecommendations] = useState([]);
  const [selectedOutfit, setSelectedOutfit] = useState(null);
  const [tryOnImage, setTryOnImage] = useState(null);
  const [sizeAnalysis, setSizeAnalysis] = useState(null);
  
  const [isCameraOn, setIsCameraOn] = useState(false);
  const webcamRef = useRef(null);

  const handleNext = (nextStep) => setStep(nextStep);

  const capture = useCallback(() => {
    const imageSrc = webcamRef.current.getScreenshot();
    // convert base64 to file
    fetch(imageSrc)
      .then(res => res.blob())
      .then(blob => {
        const file = new File([blob], "webcam_capture.jpg", { type: "image/jpeg" })
        setImageFile(file);
        setImagePreview(imageSrc);
        setIsCameraOn(false);
        handleNext('preferences');
      });
  }, [webcamRef]);

  const handleFileUpload = (e) => {
    if (e.target.files && e.target.files[0]) {
      const file = e.target.files[0];
      setImageFile(file);
      setImagePreview(URL.createObjectURL(file));
      handleNext('preferences');
    }
  };

  const processImage = async () => {
    handleNext('processing');
    try {
      // 1. Detect Skin tone
      const formData = new FormData();
      formData.append('file', imageFile);
      const skinRes = await axios.post(`${API_BASE}/detect-skin-tone`, formData);
      setSkinData(skinRes.data);

      const prefData = new FormData();
      prefData.append('gender', preferences.gender);
      prefData.append('occasion', preferences.occasion);
      if (skinRes.data.skin_tone) {
        prefData.append('skin_tone', skinRes.data.skin_tone);
      }
      
      const recRes = await axios.post(`${API_BASE}/recommend-outfits`, prefData);
      setRecommendations(recRes.data.recommendations);
      handleNext('results');

    } catch (err) {
      console.error(err);
      alert('Error during processing. Check console for details.');
      handleNext('upload');
    }
  };

  const tryOutfit = async (outfit) => {
    setSelectedOutfit(outfit);
    handleNext('processing');
    try {
      const formData = new FormData();
      formData.append('user_image', imageFile);
      formData.append('outfit_id', outfit.id);
      if (hfToken) {
          formData.append('hf_token', hfToken);
      }
      if (outfit.image_url) {
         formData.append('outfit_url', outfit.image_url.startsWith('http') ? outfit.image_url : `${ASSET_BASE}${outfit.image_url}`);
      }
      
      const res = await axios.post(`${API_BASE}/apply-outfit-mask`, formData);
      setTryOnImage(res.data.try_on_image);
      setSizeAnalysis(res.data.size_analysis);
      handleNext('tryon');
    } catch(err) {
      console.error(err);
      alert('Error applying outfit mask');
      handleNext('results');
    }
  };

  return (
    <div className="min-h-screen bg-background text-textMain relative overflow-hidden flex flex-col items-center justify-center p-4">
      
      {/* Background Decor */}
      <div className="absolute top-[-10%] left-[-10%] w-96 h-96 bg-primary/20 rounded-full blur-[120px] pointer-events-none" />
      <div className="absolute bottom-[-10%] right-[-10%] w-[30rem] h-[30rem] bg-purple-500/10 rounded-full blur-[120px] pointer-events-none" />

      {step === 'landing' && (
        <div className="text-center z-10 animate-fade-in max-w-2xl">
          <h1 className="text-5xl font-extrabold tracking-tight mb-6 bg-gradient-to-br from-white to-textMuted bg-clip-text text-transparent">
            AI-Powered Virtual Wardrobe
          </h1>
          <p className="text-lg text-textMuted mb-10">
            Upload your photo, set your mood, and let our advanced AI recommend and virtually overlay the perfect outfits—tailored to your skin tone and style.
          </p>
          <button onClick={() => handleNext('upload')} className="btn-primary text-xl px-8 py-4">
            Try Your Outfit <ArrowRight className="ml-2 w-5 h-5" />
          </button>
        </div>
      )}

      {step === 'upload' && (
        <div className="z-10 animate-slide-up w-full max-w-lg glass-card p-8 flex flex-col items-center">
          <h2 className="text-2xl font-bold mb-6">Upload Your Photo</h2>
          
          {!isCameraOn ? (
            <div className="w-full space-y-4">
              <label border="dashed" className="border-2 border-dashed border-white/20 rounded-xl p-10 flex flex-col items-center justify-center cursor-pointer hover:border-primary/50 transition-colors bg-white/5">
                <Upload className="w-10 h-10 mb-3 text-textMuted" />
                <span className="text-sm font-medium">Click to upload photo</span>
                <input type="file" accept="image/*" onChange={handleFileUpload} className="hidden" />
              </label>

              <div className="relative flex items-center py-2">
                <div className="flex-grow border-t border-white/10"></div>
                <span className="flex-shrink-0 mx-4 text-textMuted text-sm">OR</span>
                <div className="flex-grow border-t border-white/10"></div>
              </div>

              <button onClick={() => setIsCameraOn(true)} className="w-full border border-white/10 bg-white/5 hover:bg-white/10 rounded-xl py-4 flex items-center justify-center font-medium transition-colors">
                <Camera className="w-5 h-5 mr-2" /> Use Webcam
              </button>
            </div>
          ) : (
            <div className="w-full flex flex-col items-center">
              <div className="rounded-xl overflow-hidden mb-4 border border-white/10 w-full relative">
                <Webcam
                  audio={false}
                  ref={webcamRef}
                  screenshotFormat="image/jpeg"
                  className="w-full object-cover aspect-[4/3]"
                />
              </div>
              <div className="flex gap-4">
                <button onClick={capture} className="btn-primary">Take Photo</button>
                <button onClick={() => setIsCameraOn(false)} className="px-6 py-3 border border-white/10 rounded-full font-medium hover:bg-white/5 transition-colors">Cancel</button>
              </div>
            </div>
          )}
        </div>
      )}

      {step === 'preferences' && (
        <div className="z-10 animate-slide-up w-full max-w-lg glass-card p-8">
          <h2 className="text-2xl font-bold mb-6 flex items-center"><SlidersHorizontal className="mr-2 w-6 h-6" /> Preferences</h2>
          
          {imagePreview && (
            <div className="mb-6 rounded-xl overflow-hidden h-40 w-full border border-white/10 flex items-center justify-center bg-black/50">
              <img src={imagePreview} className="h-full object-contain" alt="Preview"/>
            </div>
          )}

          <div className="space-y-6">
            <div>
              <label className="block text-sm font-medium text-textMuted mb-2">Gender Category</label>
              <div className="flex gap-4">
                {['male', 'female'].map(g => (
                  <button key={g} onClick={() => setPreferences({...preferences, gender: g})}
                    className={`flex-1 py-3 rounded-lg border capitalize font-medium transition-colors
                    ${preferences.gender === g ? 'border-primary bg-primary/20 text-white' : 'border-white/10 bg-white/5 text-textMuted hover:bg-white/10'}`}>
                    {g}
                  </button>
                ))}
              </div>
            </div>

            <div>
              <label className="block text-sm font-medium text-textMuted mb-2">Occasion</label>
              <div className="grid grid-cols-2 gap-3">
                {['casual', 'party', 'formal', 'gym'].map(occ => (
                  <button key={occ} onClick={() => setPreferences({...preferences, occasion: occ})}
                    className={`py-3 rounded-lg border capitalize font-medium transition-colors
                    ${preferences.occasion === occ ? 'border-primary bg-primary/20 text-white' : 'border-white/10 bg-white/5 text-textMuted hover:bg-white/10'}`}>
                    {occ}
                  </button>
                ))}
              </div>
            </div>

            <div className="pt-4 border-t border-white/10">
              <label className="block text-sm font-medium text-textMuted mb-2">Hugging Face Access Token (Optional)</label>
              <input 
                type="password" 
                value={hfToken} 
                onChange={(e) => setHfToken(e.target.value)} 
                placeholder="hf_..." 
                className="w-full bg-white/5 border border-white/10 rounded-lg px-4 py-3 text-white placeholder-white/30 focus:outline-none focus:border-primary/50 transition-colors"
              />
              <p className="text-xs text-textMuted mt-2">Bypasses strict ZeroGPU limits for 100% accurate AI results.</p>
            </div>

            <button onClick={processImage} className="w-full btn-primary mt-4">Generate Recommendations</button>
          </div>
        </div>
      )}

      {step === 'processing' && (
        <div className="z-10 animate-fade-in flex flex-col items-center">
          <Loader2 className="w-16 h-16 animate-spin text-primary mb-4" />
          <h2 className="text-xl font-medium animate-pulse-slow">Analyzing image & hunting for outfits...</h2>
        </div>
      )}

      {step === 'results' && recommendations && (
        <div className="z-10 animate-slide-up w-full max-w-5xl">
          
          {skinData && (
            <div className="glass-card mb-8 p-6 flex flex-col md:flex-row items-center justify-between gap-6">
              <div>
                <h3 className="text-lg font-bold flex items-center mb-1"><Palette className="w-5 h-5 mr-2" /> AI Skin Analysis</h3>
                <p className="text-textMuted">Skin Tone Detected: <span className="text-white font-medium">{skinData.skin_tone}</span></p>
              </div>
              <div>
                <p className="text-sm text-textMuted mb-2 text-center md:text-left">Recommended Palette</p>
                <div className="flex gap-2">
                  {skinData.recommended_palette.map((color, idx) => (
                    <span key={idx} className="px-3 py-1 bg-white/10 rounded-full text-xs font-medium">{color}</span>
                  ))}
                </div>
              </div>
            </div>
          )}

          <div className="flex justify-between items-end mb-6">
            <h2 className="text-3xl font-extrabold">Top Picks For You</h2>
            <button onClick={() => handleNext('preferences')} className="text-sm text-primary hover:text-white transition-colors flex items-center">
              <RefreshCw className="w-4 h-4 mr-1"/> Change Preferences
            </button>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
            {recommendations.map(outfit => (
              <div key={outfit.id} className="glass-card overflow-hidden group">
                <div className="aspect-[4/5] bg-white relative overflow-hidden flex items-center justify-center p-4">
                  <img src={outfit.image_url.startsWith('http') ? outfit.image_url : `${ASSET_BASE}${outfit.image_url}`} alt={outfit.name} className="w-full h-full object-contain group-hover:scale-105 transition-transform duration-500" />
                </div>
                <div className="p-5">
                  <h3 className="font-bold text-lg mb-1 truncate">{outfit.name}</h3>
                  <p className="text-xs text-textMuted capitalize mb-4">{outfit.color} • {outfit.category}</p>
                  <button onClick={() => tryOutfit(outfit)} className="w-full py-2.5 rounded-lg bg-primary/20 text-primary border border-primary/30 hover:bg-primary hover:text-white font-medium transition-colors">
                    Virtual Try-On
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {step === 'tryon' && tryOnImage && (
        <div className="z-10 animate-slide-up w-full max-w-4xl flex flex-col items-center">
          <h2 className="text-3xl font-bold mb-8">Your Virtual Try-On</h2>
          
          <div className="flex flex-col md:flex-row gap-8 w-full glass-card p-6">
            <div className="flex-1 space-y-4">
              <h3 className="font-semibold text-textMuted text-center">Original</h3>
              <div className="rounded-xl overflow-hidden border border-white/10 aspect-[3/4] bg-black/50">
                <img src={imagePreview} className="w-full h-full object-contain" alt="Original" />
              </div>
            </div>
            <div className="flex-1 space-y-4">
              <h3 className="font-semibold text-primary text-center">With {selectedOutfit?.name}</h3>
              <div className="rounded-xl overflow-hidden border border-primary/30 aspect-[3/4] bg-black/50 ring-2 ring-primary/20">
                <img src={tryOnImage} className="w-full h-full object-contain" alt="Try On" />
              </div>
            </div>
          </div>
          
          {sizeAnalysis && (
            <div className={`mt-8 w-full max-w-2xl glass-card p-6 border ${sizeAnalysis.fits ? 'border-green-500/30' : 'border-amber-500/30'} flex flex-col md:flex-row items-center gap-6 animate-slide-up delay-300`}>
              <div className={`p-4 rounded-full ${sizeAnalysis.fits ? 'bg-green-500/20 text-green-400' : 'bg-amber-500/20 text-amber-400'}`}>
                <Ruler className="w-8 h-8" />
              </div>
              <div className="text-center md:text-left">
                <h3 className="text-xl font-bold mb-1">AI Size & Fit Analysis</h3>
                <p className="text-sm text-textMuted mb-2">Detected Body Size: <span className="font-bold text-white">{sizeAnalysis.person_size}</span> | Outfit Size: <span className="font-bold text-white">{sizeAnalysis.outfit_size}</span></p>
                <p className={`font-medium ${sizeAnalysis.fits ? 'text-green-400' : 'text-amber-400'}`}>
                  {sizeAnalysis.message}
                </p>
              </div>
            </div>
          )}
          
          <div className="flex gap-4 mt-8">
            <button onClick={() => handleNext('results')} className="px-6 py-3 border border-white/10 rounded-full font-medium hover:bg-white/5 transition-colors">
              Back to Results
            </button>
            <a href={tryOnImage} download="virtual_try_on.jpg" className="btn-primary">
              Download Image
            </a>
          </div>
        </div>
      )}

    </div>
  );
}

export default App;
