import React, { useEffect, useRef, useState } from "react";
import { Room, RoomEvent, createLocalAudioTrack } from "livekit-client";
import {
  Activity,
  Bot,
  Brain,
  Database,
  FileUp,
  Mic,
  MicOff,
  Radio,
  RefreshCw,
  Send,
  ShieldCheck,
  Sparkles,
  CheckCircle2,
  Trash2,
} from "lucide-react";
import {
  askQuery,
  createLiveKitToken,
  deleteDocument,
  getDocumentSelection,
  getHealth,
  getPrompt,
  listDocuments,
  updateDocumentSelection,
  updatePrompt,
  uploadDocument,
} from "./lib/api";
import { Card } from "./components/Card";
import { StatusPill } from "./components/StatusPill";

const DEFAULT_ROOM = "reva-demo";

export default function App() {
  const [health, setHealth] = useState(null);
  const [documents, setDocuments] = useState([]);
  const [selectedDocumentIds, setSelectedDocumentIds] = useState([]);
  const [prompt, setPrompt] = useState("");
  const [query, setQuery] = useState("");
  const [topK, setTopK] = useState(4);
  const [answer, setAnswer] = useState(null);
  const [sources, setSources] = useState([]);
  const [busy, setBusy] = useState("");
  const [error, setError] = useState("");
  const [promptSaved, setPromptSaved] = useState(false);
  const [roomName, setRoomName] = useState(DEFAULT_ROOM);
  const [identity, setIdentity] = useState(`reva-user-${Math.floor(Math.random() * 10000)}`);
  const [connected, setConnected] = useState(false);
  const [micEnabled, setMicEnabled] = useState(false);
  const [voiceLevel, setVoiceLevel] = useState(0);
  const [captionStatus, setCaptionStatus] = useState("idle");
  const [agentSpeaking, setAgentSpeaking] = useState(false);
  const [transcriptEvents, setTranscriptEvents] = useState([]);
  const [liveSources, setLiveSources] = useState([]);
  const [liveSourceQuery, setLiveSourceQuery] = useState("");
  const roomRef = useRef(null);
  const audioRef = useRef(null);
  const transcriptListRef = useRef(null);
  const localAudioTrackRef = useRef(null);
  const recognitionRef = useRef(null);
  const audioContextRef = useRef(null);
  const analyserFrameRef = useRef(null);
  const remoteAudioContextRef = useRef(null);
  const remoteAnalyserFrameRef = useRef(null);
  const remoteSilentSinceRef = useRef(0);
  const echoGuardMutedRef = useRef(false);
  const agentSpeakingRef = useRef(false);
  const agentSpeakingTimeoutRef = useRef(null);
  const isHearingUser = micEnabled && voiceLevel > 8;
  const monitorState = isHearingUser ? "hearing" : micEnabled || agentSpeaking ? "replying" : "";

  async function refresh() {
    setError("");
    const [healthData, promptData] = await Promise.all([getHealth(), getPrompt()]);
    setHealth(healthData);
    setPrompt(promptData.system_prompt);
    try {
      const [documentData, selectionData] = await Promise.all([listDocuments(), getDocumentSelection()]);
      setDocuments(documentData);
      const knownIds = new Set(documentData.map((document) => document.document_id));
      setSelectedDocumentIds(selectionData.document_ids.filter((documentId) => knownIds.has(documentId)));
    } catch {
      setDocuments([]);
      setSelectedDocumentIds([]);
    }
  }

  useEffect(() => {
    refresh().catch((err) => setError(err.message));
    return () => {
      stopLocalListeningTools();
      roomRef.current?.disconnect();
    };
  }, []);

  useEffect(() => {
    if (!transcriptListRef.current) return;
    transcriptListRef.current.scrollTo({
      top: transcriptListRef.current.scrollHeight,
      behavior: "smooth",
    });
  }, [transcriptEvents]);

  async function handleUpload(event) {
    const file = event.target.files?.[0];
    if (!file) return;
    setBusy("upload");
    setError("");
    try {
      await uploadDocument(file);
      await refresh();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy("");
      event.target.value = "";
    }
  }

  async function handlePromptSave() {
    setBusy("prompt");
    setError("");
    try {
      const updated = await updatePrompt(prompt);
      setPrompt(updated.system_prompt);
      setPromptSaved(true);
      window.setTimeout(() => setPromptSaved(false), 2200);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy("");
    }
  }

  async function handleAsk() {
    if (!query.trim()) return;
    setBusy("query");
    setError("");
    try {
      const data = await askQuery(query, topK, selectedDocumentIds);
      setAnswer(data.answer);
      setSources(data.sources);
      setLiveSourceQuery(query);
      setLiveSources(data.sources);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy("");
    }
  }

  async function connectRoom() {
    setBusy("livekit");
    setError("");
    try {
      const tokenData = await createLiveKitToken(roomName, identity);
      const room = new Room({ adaptiveStream: true, dynacast: true });
      room.on(RoomEvent.TrackSubscribed, (track) => {
        if (track.kind === "audio" && audioRef.current) {
          track.attach(audioRef.current);
          startAgentAudioGuard(track);
        }
      });
      room.on(RoomEvent.TranscriptionReceived, (segments, participant) => {
        const speaker = getTranscriptSpeaker(participant?.identity);
        segments.forEach((segment) => {
          if (!segment.text?.trim()) return;
          if (speaker === "agent") markAgentSpeaking();
          if (speaker === "you" && agentSpeakingRef.current) return;
          upsertTranscript({
            id: segment.id || `${speaker}-${segment.startTime}-${segment.endTime}`,
            speaker,
            text: segment.text,
            final: segment.final,
          });
        });
      });
      room.on(RoomEvent.DataReceived, (payload) => {
        try {
          const decodedPayload = typeof payload === "string" ? payload : new TextDecoder().decode(payload);
          const message = JSON.parse(decodedPayload);
          if (message.type !== "rag_sources") return;
          setLiveSourceQuery(message.query || "");
          setLiveSources(Array.isArray(message.sources) ? message.sources : []);
        } catch (err) {
          setError(`Unable to read live RAG sources: ${err.message}`);
        }
      });
      room.on(RoomEvent.Disconnected, () => {
        setConnected(false);
        setMicEnabled(false);
        stopAgentAudioGuard();
        stopLocalListeningTools();
      });
      await room.connect(tokenData.url, tokenData.token);
      roomRef.current = room;
      setConnected(true);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy("");
    }
  }

  async function toggleMic() {
    if (!roomRef.current) return;
    if (micEnabled) {
      stopPublishedMic();
      stopLocalListeningTools();
      setMicEnabled(false);
      return;
    }
    const track = await createLocalAudioTrack({
      echoCancellation: true,
      noiseSuppression: true,
      autoGainControl: true,
      channelCount: 1,
    });
    localAudioTrackRef.current = track;
    await roomRef.current.localParticipant.publishTrack(track);
    startVoiceMeter(track);
    startBrowserCaptioning();
    setMicEnabled(true);
  }

  function disconnectRoom() {
    stopPublishedMic();
    stopAgentAudioGuard();
    stopLocalListeningTools();
    roomRef.current?.disconnect();
    roomRef.current = null;
    setConnected(false);
    setMicEnabled(false);
    setLiveSources([]);
    setLiveSourceQuery("");
  }

  async function toggleDocumentSelection(documentId) {
    const nextSelection = selectedDocumentIds.includes(documentId)
      ? selectedDocumentIds.filter((selectedId) => selectedId !== documentId)
      : [...selectedDocumentIds, documentId];
    setSelectedDocumentIds(nextSelection);
    try {
      const updated = await updateDocumentSelection(nextSelection);
      setSelectedDocumentIds(updated.document_ids);
    } catch (err) {
      setError(err.message);
    }
  }

  async function clearDocumentSelection() {
    setSelectedDocumentIds([]);
    try {
      await updateDocumentSelection([]);
    } catch (err) {
      setError(err.message);
    }
  }

  async function handleDeleteDocument(event, documentId) {
    event.stopPropagation();
    setBusy(`delete-${documentId}`);
    setError("");
    try {
      await deleteDocument(documentId);
      setDocuments((currentDocuments) =>
        currentDocuments.filter((document) => document.document_id !== documentId),
      );
      setSelectedDocumentIds((currentIds) => currentIds.filter((selectedId) => selectedId !== documentId));
      setSources((currentSources) => currentSources.filter((source) => source.document_id !== documentId));
      setLiveSources((currentSources) => currentSources.filter((source) => source.document_id !== documentId));
      await refresh();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy("");
    }
  }

  function appendTranscript(speaker, text) {
    setTranscriptEvents((events) => [
      ...events.slice(-11),
      {
        id: `${speaker}-${Date.now()}-${Math.random()}`,
        speaker,
        text,
        final: true,
      },
    ]);
  }

  function upsertTranscript(event) {
    setTranscriptEvents((events) => {
      const next = [...events];
      const existingIndex = next.findIndex((item) => item.id === event.id);
      if (existingIndex >= 0) {
        next[existingIndex] = { ...next[existingIndex], ...event };
        return next.slice(-12);
      }
      return [...next.slice(-11), event];
    });
  }

  function getTranscriptSpeaker(participantIdentity) {
    if (!participantIdentity) return "agent";
    if (participantIdentity === identity) return "you";
    if (participantIdentity.startsWith("reva-user")) return "you";
    return "agent";
  }

  function stopPublishedMic() {
    if (!roomRef.current) return;
    roomRef.current.localParticipant.audioTrackPublications.forEach((publication) => {
      if (publication.track) {
        roomRef.current.localParticipant.unpublishTrack(publication.track);
        publication.track.stop();
      }
    });
    localAudioTrackRef.current = null;
  }

  function setEchoGuardMuted(shouldMute) {
    const track = localAudioTrackRef.current;
    if (!track || echoGuardMutedRef.current === shouldMute) return;

    if (shouldMute) {
      track.mute?.();
      if (track.mediaStreamTrack) track.mediaStreamTrack.enabled = false;
      echoGuardMutedRef.current = true;
      return;
    }

    if (track.mediaStreamTrack) track.mediaStreamTrack.enabled = true;
    track.unmute?.();
    echoGuardMutedRef.current = false;
  }

  function startVoiceMeter(track) {
    stopVoiceMeter();
    const mediaTrack = track.mediaStreamTrack;
    if (!mediaTrack) return;

    const AudioContextClass = window.AudioContext || window.webkitAudioContext;
    if (!AudioContextClass) return;

    const audioContext = new AudioContextClass();
    const analyser = audioContext.createAnalyser();
    analyser.fftSize = 512;
    const source = audioContext.createMediaStreamSource(new MediaStream([mediaTrack]));
    const samples = new Uint8Array(analyser.fftSize);
    source.connect(analyser);
    audioContextRef.current = audioContext;

    const tick = () => {
      analyser.getByteTimeDomainData(samples);
      let sum = 0;
      for (const sample of samples) {
        const value = (sample - 128) / 128;
        sum += value * value;
      }
      const level = Math.min(100, Math.round(Math.sqrt(sum / samples.length) * 180));
      setVoiceLevel(level);
      analyserFrameRef.current = window.requestAnimationFrame(tick);
    };
    tick();
  }

  function stopVoiceMeter() {
    if (analyserFrameRef.current) {
      window.cancelAnimationFrame(analyserFrameRef.current);
      analyserFrameRef.current = null;
    }
    audioContextRef.current?.close().catch(() => {});
    audioContextRef.current = null;
    setVoiceLevel(0);
  }

  function startAgentAudioGuard(track) {
    stopAgentAudioGuard();
    const mediaTrack = track.mediaStreamTrack;
    if (!mediaTrack) return;

    const AudioContextClass = window.AudioContext || window.webkitAudioContext;
    if (!AudioContextClass) return;

    const audioContext = new AudioContextClass();
    const analyser = audioContext.createAnalyser();
    analyser.fftSize = 512;
    const source = audioContext.createMediaStreamSource(new MediaStream([mediaTrack]));
    const samples = new Uint8Array(analyser.fftSize);
    source.connect(analyser);
    remoteAudioContextRef.current = audioContext;
    remoteSilentSinceRef.current = Date.now();

    const tick = () => {
      analyser.getByteTimeDomainData(samples);
      let sum = 0;
      for (const sample of samples) {
        const value = (sample - 128) / 128;
        sum += value * value;
      }
      const remoteLevel = Math.min(100, Math.round(Math.sqrt(sum / samples.length) * 180));

      if (remoteLevel > 5) {
        remoteSilentSinceRef.current = Date.now();
        markAgentSpeaking();
        setEchoGuardMuted(true);
      } else if (Date.now() - remoteSilentSinceRef.current > 900) {
        setEchoGuardMuted(false);
      }

      remoteAnalyserFrameRef.current = window.requestAnimationFrame(tick);
    };
    tick();
  }

  function stopAgentAudioGuard() {
    if (remoteAnalyserFrameRef.current) {
      window.cancelAnimationFrame(remoteAnalyserFrameRef.current);
      remoteAnalyserFrameRef.current = null;
    }
    setEchoGuardMuted(false);
    remoteAudioContextRef.current?.close().catch(() => {});
    remoteAudioContextRef.current = null;
  }

  function startBrowserCaptioning() {
    stopBrowserCaptioning();
    const SpeechRecognitionClass = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRecognitionClass) {
      setCaptionStatus("unsupported");
      return;
    }

    const recognition = new SpeechRecognitionClass();
    recognition.continuous = true;
    recognition.interimResults = true;
    recognition.lang = "en-US";
    recognition.onstart = () => setCaptionStatus("listening");
    recognition.onend = () => {
      setCaptionStatus((status) => (status === "listening" ? "stopped" : status));
    };
    recognition.onerror = (event) => {
      setCaptionStatus(event.error || "error");
    };
    recognition.onresult = (event) => {
      if (agentSpeakingRef.current) return;
      let interim = "";
      for (let index = event.resultIndex; index < event.results.length; index += 1) {
        const result = event.results[index];
        const text = result[0]?.transcript?.trim();
        if (!text) continue;
        if (result.isFinal) {
          appendTranscript("you", text);
        } else {
          interim = `${interim} ${text}`.trim();
        }
      }
      if (interim) {
        upsertTranscript({
          id: "browser-interim-you",
          speaker: "you",
          text: interim,
          final: false,
        });
      }
    };
    recognitionRef.current = recognition;
    try {
      recognition.start();
    } catch (err) {
      setCaptionStatus(err.message || "error");
    }
  }

  function stopBrowserCaptioning() {
    try {
      recognitionRef.current?.stop();
    } catch {
      // Browser speech recognition can throw if stopped before it fully starts.
    }
    recognitionRef.current = null;
    setCaptionStatus("idle");
  }

  function stopLocalListeningTools() {
    stopVoiceMeter();
    stopBrowserCaptioning();
    setAgentSpeaking(false);
    agentSpeakingRef.current = false;
    if (agentSpeakingTimeoutRef.current) {
      window.clearTimeout(agentSpeakingTimeoutRef.current);
      agentSpeakingTimeoutRef.current = null;
    }
  }

  function markAgentSpeaking() {
    setAgentSpeaking(true);
    agentSpeakingRef.current = true;
    if (agentSpeakingTimeoutRef.current) {
      window.clearTimeout(agentSpeakingTimeoutRef.current);
    }
    agentSpeakingTimeoutRef.current = window.setTimeout(() => {
      setAgentSpeaking(false);
      agentSpeakingRef.current = false;
      agentSpeakingTimeoutRef.current = null;
    }, 2600);
  }

  return (
    <main className="app-shell">
      <header className="hero">
        <div>
          <div className="eyebrow">
            <Sparkles size={16} />
            Real-time RAG voice agent
          </div>
          <h1>REVA Voice AI</h1>
          <p>
            LiveKit voice, MongoDB Atlas Vector Search, Groq reasoning, Deepgram STT,
            and ElevenLabs speech in one clean control plane.
          </p>
        </div>
        <div className="status-strip">
          <StatusPill active={!!health?.configured?.mongodb}>MongoDB</StatusPill>
          <StatusPill active={!!health?.configured?.groq}>Groq</StatusPill>
          <StatusPill active={!!health?.configured?.deepgram}>Deepgram</StatusPill>
          <StatusPill active={!!health?.configured?.elevenlabs}>ElevenLabs</StatusPill>
          <StatusPill active={!!health?.configured?.livekit}>LiveKit</StatusPill>
        </div>
      </header>

      {error && <div className="alert">{error}</div>}

      <section className="metrics">
        <div>
          <Activity size={18} />
          <span>Backend</span>
          <strong>{health?.status || "checking"}</strong>
        </div>
        <div>
          <Database size={18} />
          <span>KB Docs</span>
          <strong>{health?.kb_documents ?? documents.length}</strong>
        </div>
        <div>
          <Brain size={18} />
          <span>LLM</span>
          <strong>llama-3.1-8b-instant</strong>
        </div>
      </section>

      <div className="grid">
        <Card
          icon={FileUp}
          title="Knowledge Base"
          action={
            <button className="icon-btn" onClick={() => refresh().catch((err) => setError(err.message))}>
              <RefreshCw size={16} />
            </button>
          }
        >
          <label className="upload-zone">
            <input type="file" accept=".pdf,.docx,.txt,.md,.csv" onChange={handleUpload} />
            <Database size={22} />
            <span>{busy === "upload" ? "Indexing document..." : "Upload PDF, DOCX, TXT, MD, or CSV"}</span>
          </label>
          <div className="doc-list">
            {documents.length === 0 && <p className="muted">No documents indexed yet.</p>}
            {documents.map((doc) => (
              <button
                className={`doc-row ${selectedDocumentIds.includes(doc.document_id) ? "doc-selected" : ""}`}
                key={doc.document_id}
                onClick={() => toggleDocumentSelection(doc.document_id)}
                type="button"
              >
                <span>{doc.filename}</span>
                <span className="doc-actions">
                  <small>{selectedDocumentIds.includes(doc.document_id) ? "selected" : `${doc.chunk_count} chunks`}</small>
                  <button
                    aria-label={`Delete ${doc.filename}`}
                    className="doc-delete"
                    disabled={busy === `delete-${doc.document_id}`}
                    onClick={(event) => handleDeleteDocument(event, doc.document_id)}
                    type="button"
                  >
                    <Trash2 size={15} />
                  </button>
                </span>
              </button>
            ))}
          </div>
          <div className="selection-summary">
            <span>
              {selectedDocumentIds.length === 0
                ? "No filter: searching all documents"
                : `${selectedDocumentIds.length} document${selectedDocumentIds.length > 1 ? "s" : ""} selected`}
            </span>
            {selectedDocumentIds.length > 0 && (
              <button className="text-btn" onClick={clearDocumentSelection} type="button">
                Clear
              </button>
            )}
          </div>
        </Card>

        <Card icon={Bot} title="Agent Prompt">
          <textarea value={prompt} onChange={(event) => setPrompt(event.target.value)} />
          <button
            className={promptSaved ? "success" : "primary"}
            onClick={handlePromptSave}
            disabled={busy === "prompt"}
          >
            {promptSaved ? <CheckCircle2 size={16} /> : <ShieldCheck size={16} />}
            {promptSaved ? "Saved" : "Save prompt"}
          </button>
        </Card>

        <Card icon={Send} title="RAG Query Console">
          <div className="query-row">
            <input
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              placeholder="Ask something from the uploaded documents..."
              onKeyDown={(event) => event.key === "Enter" && handleAsk()}
            />
            <button className="primary icon-label" onClick={handleAsk} disabled={busy === "query"}>
              <Send size={16} />
              Ask
            </button>
          </div>
          <label className="slider-label">
            Sources: {topK}
            <input type="range" min="1" max="10" value={topK} onChange={(event) => setTopK(Number(event.target.value))} />
          </label>
          <p className="muted query-scope">
            Scope: {selectedDocumentIds.length === 0 ? "all uploaded documents" : "selected documents only"}
          </p>
          {answer && (
            <div className="answer">
              <h3>Answer</h3>
              <p>{answer}</p>
            </div>
          )}
          {sources.length > 0 && (
            <div className="sources">
              {sources.map((source) => (
                <details key={`${source.document_id}-${source.chunk_index}`}>
                  <summary>
                    {source.filename} - score {source.score.toFixed(3)}
                  </summary>
                  <p>{source.text}</p>
                </details>
              ))}
            </div>
          )}
        </Card>

        <Card icon={Radio} title="LiveKit Voice Room" className="voice-card">
          <div className="two-inputs">
            <input value={roomName} onChange={(event) => setRoomName(event.target.value)} placeholder="Room" />
            <input value={identity} onChange={(event) => setIdentity(event.target.value)} placeholder="Identity" />
          </div>
          <div className={`voice-monitor ${micEnabled ? "monitor-on" : ""} ${monitorState}`}>
            <div className="pulse-ring" style={{ "--level": `${Math.max(14, voiceLevel)}%` }}>
              <Mic size={30} />
            </div>
            <div className="voice-monitor-copy">
              <strong>{isHearingUser ? "Voice active" : agentSpeaking ? "REVA replying" : micEnabled ? "Mic ready" : "Mic off"}</strong>
              <span>
                {captionStatus === "listening"
                  ? "Captions active"
                  : captionStatus === "unsupported"
                    ? "Captions unavailable; voice still streams to REVA"
                    : "Connect and enable mic"}
              </span>
            </div>
            <div className="voice-bars" aria-label="Microphone level">
              {Array.from({ length: 18 }).map((_, index) => (
                <i
                  key={index}
                  className={voiceLevel > index * 5 ? "bar-on" : ""}
                  style={{ "--bar-delay": `${index * 35}ms` }}
                />
              ))}
            </div>
          </div>
          <div className="voice-actions">
            {!connected ? (
              <button className="primary" onClick={connectRoom} disabled={busy === "livekit"}>
                <Radio size={16} />
                Connect
              </button>
            ) : (
              <>
                <button className="success" disabled>
                  <CheckCircle2 size={16} />
                  Connected
                </button>
                <button className={micEnabled ? "danger" : "primary"} onClick={toggleMic}>
                  {micEnabled ? <MicOff size={16} /> : <Mic size={16} />}
                  {micEnabled ? "Mute mic" : "Enable mic"}
                </button>
                <button className="secondary" onClick={disconnectRoom}>
                  Disconnect
                </button>
              </>
            )}
          </div>
          <audio ref={audioRef} autoPlay />
          <div className="live-insights">
            <div className="transcript-panel">
              <div className="transcript-head">
                <span>Live Transcript</span>
                <small>{isHearingUser ? "green" : agentSpeaking || micEnabled ? "red" : "idle"}</small>
              </div>
              <div className="transcript-list" ref={transcriptListRef}>
                {transcriptEvents.length === 0 && (
                  <div className="transcript-empty">Speech text will appear here.</div>
                )}
                {transcriptEvents.map((event, index) => (
                  <div className={`transcript-line ${event.speaker}`} key={`${event.speaker}-${index}`}>
                    <strong>
                      {event.speaker}
                      {!event.final ? " live" : ""}
                    </strong>
                    <p>{event.text}</p>
                  </div>
                ))}
              </div>
            </div>
            <div className="sources-panel">
              <div className="transcript-head">
                <span>Sources Used</span>
                <small>{liveSources.length ? `${liveSources.length} chunks` : "waiting"}</small>
              </div>
              {liveSourceQuery && (
                <div className="source-query">
                  <strong>Last question</strong>
                  <p>{liveSourceQuery}</p>
                </div>
              )}
              <div className="source-list">
                {liveSources.length === 0 && (
                  <div className="transcript-empty">RAG chunks used by the live agent will appear here.</div>
                )}
                {liveSources.map((source, index) => (
                  <div className="source-card" key={`${source.document_id}-${source.chunk_index}-${index}`}>
                    <div className="source-meta">
                      <strong>{source.filename}</strong>
                      <small>
                        chunk {source.chunk_index} - score {Number(source.score || 0).toFixed(3)}
                      </small>
                    </div>
                    <p>{source.text}</p>
                  </div>
                ))}
              </div>
            </div>
          </div>
          <p className="muted">Left shows live speech. Right shows the exact RAG chunks the voice agent retrieved for the latest answer.</p>
        </Card>
      </div>
    </main>
  );
}
