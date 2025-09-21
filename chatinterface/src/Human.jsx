import React, { useState, useRef } from "react";
import { Canvas, useFrame } from "@react-three/fiber";
import { OrbitControls, useGLTF } from "@react-three/drei";

function ManAvatarWithLipSync({ lipSyncData, audioRef }) {
  const { scene } = useGLTF("/models/casual_man.glb");
  const meshRef = useRef();

  useFrame(() => {
    if (!audioRef.current || !meshRef.current) return;
    const currentTime = audioRef.current.currentTime;
    if (meshRef.current.morphTargetInfluences) {
      for (let i = 0; i < meshRef.current.morphTargetInfluences.length; i++) {
        meshRef.current.morphTargetInfluences[i] = 0;
      }
    }
    const currentCue = lipSyncData.find(
      (cue) => currentTime >= cue.start && currentTime < cue.end
    );
    if (currentCue && meshRef.current.morphTargetDictionary) {
      const index = meshRef.current.morphTargetDictionary[currentCue.morphTargetName];
      if (index !== undefined) {
        meshRef.current.morphTargetInfluences[index] = 1;
      }
    }
  });

  return (
    <primitive
      ref={meshRef}
      object={scene}
      position={[1.1, -6.7, 0]}
      rotation={[0, 0, 0]}
      scale={4}
      dispose={null}
    />
  );
}

// Speech text box component
function SpeechTextBox({ text }) {
  return (
    <div
      style={{
        position: "absolute",
        left: 40,
        top: "22%",
        width: "28vw",
        height: "fit-content",
        background: "rgba(255,255,255,0.18)",
        color: "#21334a",
        borderRadius: "18px",
        boxShadow: "0 2px 14px rgba(0,0,0,0.04)",
        fontSize: "1.6rem",
        padding: "2rem",
        zIndex: 2,
        pointerEvents: "none"
      }}
    >
      {text}
    </div>
  );
}

// New input text box component with mic and file upload button
function InputTextBox() {
  const [inputValue, setInputValue] = useState("");
  const fileInputRef = useRef(null);

  const handleInputChange = (event) => {
    setInputValue(event.target.value);
  };

  const handleFileButtonClick = () => {
    fileInputRef.current.click();
  };

  const handleFileChange = (event) => {
    const files = event.target.files;
    console.log("Selected files:", files);
    // You can add logic here to handle the file upload
  };

  return (
    <div
      style={{
        position: "absolute",
        left: "40px",
        bottom: "40px",
        display: "flex",
        alignItems: "center",
        width: "400px",
        height: "60px",
        background: "rgba(255,255,255,0.18)",
        borderRadius: "30px",
        boxShadow: "0 2px 14px rgba(0,0,0,0.04)",
        padding: "0 20px",
        zIndex: 2,
      }}
    >
      {/* Hidden file input element */}
      <input
        type="file"
        ref={fileInputRef}
        onChange={handleFileChange}
        style={{ display: "none" }}
        multiple // Allows multiple file selection
      />
      {/* File attachment button */}
      <button
        onClick={handleFileButtonClick}
        style={{
          background: "none",
          border: "none",
          cursor: "pointer",
          marginRight: "10px",
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
        }}
      >
        <svg
          xmlns="http://www.w3.org/2000/svg"
          width="22"
          height="22"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth="2"
          strokeLinecap="round"
          strokeLinejoin="round"
          style={{ cursor: "pointer" }}
        >
          <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>
          <polyline points="14 2 14 8 20 8"/>
        </svg>
      </button>

      <input
        type="text"
        placeholder="Type a message..."
        value={inputValue}
        onChange={handleInputChange}
        style={{
          flex: 1,
          height: "100%",
          border: "none",
          background: "transparent",
          outline: "none",
          color: "#21334a",
          fontSize: "1rem",
        }}
      />
      {/* Microphone button */}
      <button
        style={{
          background: "none",
          border: "none",
          cursor: "pointer",
          marginLeft: "10px",
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
        }}
      >
        <svg
          xmlns="http://www.w3.org/2000/svg"
          width="24"
          height="24"
          viewBox="0 0 24 24"
          fill="none"
          stroke="#21334a"
          strokeWidth="2"
          strokeLinecap="round"
          strokeLinejoin="round"
        >
          <path d="M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3z"></path>
          <path d="M19 10v2a7 7 0 0 1-14 0v-2"></path>
          <line x1="12" y1="19" x2="12" y2="22"></line>
        </svg>
      </button>
    </div>
  );
}

export default function Human({ onToggleView }) {
  const [speechText, setSpeechText] = useState("Hello, how can I help?");
  const audioRef = useRef();
  const lipSyncData = [
    { start: 0, end: 0.5, morphTargetName: "mouthOpen" },
    { start: 0.5, end: 1.0, morphTargetName: "mouthSmile" },
    { start: 1.0, end: 1.5, morphTargetName: "mouthOpen" },
    { start: 1.5, end: 2.0, morphTargetName: "mouthSmile" },
  ];
  return (
    <div style={{ width: "100vw", height: "100vh", position: "relative" }}>
      <button
        style={{
          position: "absolute",
          top: "10px",
          left: "10px",
          zIndex: 10,
          background: "Black",
          border: "none",
          padding: "10px 20px",
          borderRadius: "5px",
          cursor: "pointer",
        }}
        onClick={() => onToggleView(false)}
      >
        Back to Chat
      </button>
      <SpeechTextBox text={speechText} />
      <InputTextBox />
      <audio
        ref={audioRef}
        src="/path-to-your-tts-audio.mp3"
        style={{ display: "none" }}
        autoPlay
      />
      <Canvas
        style={{ background: "linear-gradient(135deg, #43cea2 0%, #185a9d 100%)" }}
        camera={{ position: [0.75, 1.1, 2.75], fov: 38 }}
      >
        <ambientLight intensity={0.9} />
        <directionalLight position={[5, 10, 5]} intensity={1} />
        <ManAvatarWithLipSync lipSyncData={lipSyncData} audioRef={audioRef} />
        <OrbitControls
          enablePan={false}
          enableZoom={false}
          enableRotate={false}
          minPolarAngle={Math.PI / 2.3}
          maxPolarAngle={Math.PI / 2.5}
        />
      </Canvas>
    </div>
  );
}