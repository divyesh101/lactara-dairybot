import { useState, useRef, useEffect } from 'react';

export default function InputBar({ onSendMessage, onStop, isTyping = false, isDarkMode }) {
  const [text, setText] = useState('');
  const [base64Image, setBase64Image] = useState(null);
  const [isRecording, setIsRecording] = useState(false);
  const [placeholderIndex, setPlaceholderIndex] = useState(0);
  const [isDragging, setIsDragging] = useState(false);
  // Phase 4c — when true, the next send forces the live web agent on.
  // Auto-clears after the message is sent so this stays an explicit,
  // per-message decision (no accidental "always-on" web costs).
  const [deepResearch, setDeepResearch] = useState(false);
  
  const fileInputRef = useRef(null);
  const textareaRef = useRef(null);
  const recognitionRef = useRef(null);

  const placeholders = [
    "Ask me anything about dairy...",
    "Paste an image of cattle to analyze (Ctrl+V)...",
    "What is the ideal feed ratio?",
    "How to detect mastitis early?",
    "Click the microphone to speak..."
  ];

  useEffect(() => {
    const interval = setInterval(() => {
      setPlaceholderIndex(p => (p + 1) % placeholders.length);
    }, 3000);
    return () => clearInterval(interval);
  }, []);

  useEffect(() => {
    if ('webkitSpeechRecognition' in window) {
      const recognition = new window.webkitSpeechRecognition();
      recognition.continuous = true;
      recognition.interimResults = true;
      recognition.lang = 'en-US'; // Or dynamically set to hi-IN based on user preference

      recognition.onresult = (event) => {
        let finalTranscript = '';
        for (let i = event.resultIndex; i < event.results.length; ++i) {
          if (event.results[i].isFinal) {
            finalTranscript += event.results[i][0].transcript;
          }
        }
        
        if (finalTranscript) {
          // Smart Dictation: Clean out spoken emojis or punctuation artifacts
          const cleanedText = finalTranscript
            .replace(/smiley face/gi, '')
            .replace(/laughing emoji/gi, '')
            .replace(/thumbs up/gi, '')
            .replace(/sad face/gi, '')
            .replace(/crying emoji/gi, '')
            .trim();
            
          if (cleanedText) {
            setText(prev => (prev ? prev + ' ' + cleanedText : cleanedText));
          }
        }
      };

      recognition.onerror = (event) => {
        console.error("Speech recognition error", event.error);
        setIsRecording(false);
      };

      recognition.onend = () => {
        setIsRecording(false);
      };

      recognitionRef.current = recognition;
    }
  }, []);

  const compressImage = (file) => {
    return new Promise((resolve) => {
      const reader = new FileReader();
      reader.onload = (e) => {
        const img = new Image();
        img.onload = () => {
          const canvas = document.createElement('canvas');
          const MAX_WIDTH = 1200;
          const MAX_HEIGHT = 1200;
          let width = img.width;
          let height = img.height;

          if (width > height) {
            if (width > MAX_WIDTH) {
              height *= MAX_WIDTH / width;
              width = MAX_WIDTH;
            }
          } else {
            if (height > MAX_HEIGHT) {
              width *= MAX_HEIGHT / height;
              height = MAX_HEIGHT;
            }
          }
          canvas.width = width;
          canvas.height = height;
          const ctx = canvas.getContext('2d');
          ctx.drawImage(img, 0, 0, width, height);
          resolve(canvas.toDataURL('image/jpeg', 0.8));
        };
        img.src = e.target.result;
      };
      reader.readAsDataURL(file);
    });
  };

  const handleImageFile = async (file) => {
    if (!file.type.startsWith('image/')) {
        alert("Please upload an image file.");
        return;
    }
    if (file.size > 15 * 1024 * 1024) {
        alert("Image is too large. Please use an image under 15MB.");
        return;
    }
    const compressed = await compressImage(file);
    setBase64Image(compressed);
  };

  const handleImageUpload = (e) => {
    const file = e.target.files[0];
    if (file) handleImageFile(file);
    e.target.value = null;
  };

  const handlePaste = (e) => {
    const items = e.clipboardData?.items;
    if (!items) return;
    for (let i = 0; i < items.length; i++) {
      if (items[i].type.indexOf('image') !== -1) {
        const blob = items[i].getAsFile();
        handleImageFile(blob);
        e.preventDefault();
        break;
      }
    }
  };

  const toggleRecording = () => {
    if (isRecording) {
      recognitionRef.current?.stop();
      setIsRecording(false);
    } else {
      if (recognitionRef.current) {
        recognitionRef.current.start();
        setIsRecording(true);
      } else {
        alert("Speech recognition is not supported in this browser.");
      }
    }
  };

  const handleDragOver = (e) => {
    e.preventDefault();
    setIsDragging(true);
  };

  const handleDragLeave = (e) => {
    e.preventDefault();
    setIsDragging(false);
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setIsDragging(false);
    const file = e.dataTransfer.files[0];
    if (file) handleImageFile(file);
  };

  const handleSend = () => {
    if (!text.trim() && !base64Image) return;
    if (isRecording) {
      recognitionRef.current?.stop();
      setIsRecording(false);
    }
    onSendMessage(text, base64Image, { deepResearch });
    setText('');
    setBase64Image(null);
    setDeepResearch(false); // explicit per-message decision
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const handleInput = (e) => {
    setText(e.target.value);
    // Auto-resize
    e.target.style.height = 'auto';
    e.target.style.height = Math.min(e.target.scrollHeight, 200) + 'px';
  };

  return (
    <div 
      className="w-full max-w-5xl 2xl:max-w-6xl mx-auto p-4 z-20"
      onDragOver={handleDragOver}
      onDragLeave={handleDragLeave}
      onDrop={handleDrop}
    >
      <div
        className={`composer-shell overflow-hidden flex flex-col ${isDragging ? 'is-dragging' : ''}`}
      >
        {/* Drag Overlay */}
        {isDragging && !base64Image && (
          <div
            className="absolute inset-0 z-50 flex items-center justify-center backdrop-blur-sm rounded-2xl border-2 border-dashed"
            style={{
              backgroundColor:
                'color-mix(in srgb, var(--color-bg-elevated) 90%, transparent)',
              borderColor: 'var(--feat-primary, var(--color-brand-primary))',
            }}
          >
            <div
              className="flex flex-col items-center"
              style={{ color: 'var(--feat-primary, var(--color-brand-primary))' }}
            >
              <span className="material-symbols-outlined text-4xl mb-2 animate-bounce">upload_file</span>
              <span className="font-bold">Drop image here</span>
            </div>
          </div>
        )}
        {/* Deep Research armed-state banner. Stays as a subtle ribbon
            above the textarea so the user knows the next send will be
            slow + paid. */}
        {deepResearch && (
          <div
            className="px-4 pt-3 pb-1 flex items-center gap-2 text-[11px] font-semibold animate-fade-in"
            style={{ color: 'var(--feat-primary, var(--color-brand-primary))' }}
          >
            <span className="material-symbols-outlined text-[14px]">travel_explore</span>
            Deep Research armed — next message will hit live web sources (~30 s).
            <button
              type="button"
              onClick={() => setDeepResearch(false)}
              className="ml-auto underline opacity-70 hover:opacity-100"
            >
              cancel
            </button>
          </div>
        )}

        {/* Image Preview Area */}
        {base64Image && (
          <div className="px-4 pt-4 pb-1 flex items-start">
            <div className={`relative group rounded-xl overflow-hidden border-2 shadow-lg animate-fade-in ${
              isDarkMode ? 'border-[#222826]' : 'border-gray-100'
            }`}>
              <img src={base64Image} alt="Upload preview" className="h-20 w-20 object-cover" />
              <button 
                onClick={() => setBase64Image(null)}
                className={`absolute inset-0 text-white opacity-0 group-hover:opacity-100 flex items-center justify-center transition-opacity ${
                  isDarkMode ? 'bg-[#0F1110]/60' : 'bg-black/40'
                }`}
              >
                <span className="material-symbols-outlined">close</span>
              </button>
            </div>
          </div>
        )}

        <div className="flex items-end gap-1.5 sm:gap-2 px-3 py-2 sm:px-4 sm:py-2.5 flex-wrap sm:flex-nowrap">
          <input 
            type="file" 
            accept="image/*" 
            ref={fileInputRef} 
            className="hidden" 
            onChange={handleImageUpload} 
          />
          <button
            onClick={() => fileInputRef.current?.click()}
            className="composer-chip flex-shrink-0"
            title="Upload Image"
            aria-label="Upload image"
          >
            <span className="material-symbols-outlined text-[20px]">image</span>
          </button>

          <button
            onClick={toggleRecording}
            className="composer-chip flex-shrink-0"
            data-active={isRecording ? 'true' : undefined}
            style={
              isRecording
                ? {
                    background: 'linear-gradient(135deg, #DD6363 0%, #A03333 100%)',
                    color: '#FFFFFF',
                    border: '1px solid transparent',
                  }
                : undefined
            }
            title={isRecording ? 'Stop Recording' : 'Voice Message'}
            aria-label={isRecording ? 'Stop recording' : 'Voice message'}
          >
            <span className={`material-symbols-outlined text-[20px] ${isRecording ? 'animate-pulse' : ''}`}>
              {isRecording ? 'mic_off' : 'mic'}
            </span>
          </button>

          {/* Deep Research toggle. Active = next message will force the
              live Tavily web agent on regardless of corpus confidence.
              Auto-clears after send. */}
          <button
            onClick={() => setDeepResearch((s) => !s)}
            className="composer-chip composer-chip-deep flex-shrink-0"
            data-active={deepResearch ? 'true' : undefined}
            title={
              deepResearch
                ? 'Deep Research: ON — next message will hit live web sources (~30 s)'
                : 'Deep Research — force live web search for the next message'
            }
            aria-pressed={deepResearch}
            aria-label="Toggle deep research mode"
          >
            <span className="material-symbols-outlined text-[20px]">travel_explore</span>
          </button>

          <textarea
            ref={textareaRef}
            value={text}
            onChange={handleInput}
            onKeyDown={handleKeyDown}
            onPaste={handlePaste}
            placeholder={placeholders[placeholderIndex]}
            className="flex-1 bg-transparent border-none focus:ring-0 focus:outline-none py-2.5 px-1 resize-none max-h-[200px] text-[15px] md:text-base no-scrollbar"
            style={{ color: 'var(--color-ink-primary)' }}
            rows={1}
          />

          {isTyping ? (
            // Stop generating — replaces Send while a response is in flight.
            // Aborts the fetch AND stops the typing animation. Pulsing red
            // halo signals "actively working, click to abort".
            <button
              onClick={onStop}
              className="composer-stop flex-shrink-0"
              title="Stop generating"
              aria-label="Stop generating"
            >
              <span className="material-symbols-outlined text-[22px]">stop</span>
            </button>
          ) : (
            <button
              onClick={handleSend}
              disabled={!text.trim() && !base64Image}
              className="composer-send flex-shrink-0"
              title="Send Message"
              aria-label="Send"
            >
              <span className="material-symbols-outlined text-[22px]">send</span>
            </button>
          )}
        </div>
      </div>
      <div className="flex items-center justify-between mt-2 px-3">
        <p
          className="text-[10.5px] font-medium tracking-wide"
          style={{ color: 'var(--color-ink-muted)', opacity: 0.75 }}
        >
          DairyBot can make mistakes. Verify important details.
        </p>
        {text.length > 500 && (
          <p
            className={`text-[10px] font-mono font-medium tabular-nums ${
              text.length > 1500 ? 'text-red-500' : 'text-gray-500'
            }`}
            title="Long messages may produce slower or weaker responses."
          >
            {text.length.toLocaleString()} / 2000 chars
          </p>
        )}
      </div>
    </div>
  );
}
