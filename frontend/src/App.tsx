import React, { useState, useEffect, useRef } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import './App.css';

const TILE_COLORS = ['blue', 'yellow', 'red', 'black', 'white', 'first_player'];

function App() {
  const [gameState, setGameState] = useState<any>(null);
  const [selectedTiles, setSelectedTiles] = useState<any>(null);
  const [roomId, setRoomId] = useState('lobby');
  const [inGame, setInGame] = useState(false);
  const ws = useRef<WebSocket | null>(null);

  const connect = (id: string) => {
    if (ws.current) ws.current.close();
    const url = `ws://localhost:8000/ws/${id}`;
    ws.current = new WebSocket(url);
    ws.current.onmessage = (event) => {
      const data = JSON.parse(event.data);
      if (data.type === 'state_update') {
        setGameState(data.state);
        setSelectedTiles(null);
        setInGame(true);
      }
    };
  };

  const handleFactoryClick = (factoryIdx: number, color: string, tiles: string[]) => {
    if (gameState.current_player_idx !== 0) return; 
    setSelectedTiles({ source: 'factory', factory_idx: factoryIdx, color, tiles });
  };

  const handleCenterClick = (color: string, tiles: string[]) => {
    setSelectedTiles({ source: 'center', color, tiles });
  };

  const handleLineClick = (lineIdx: number | null) => {
    if (!selectedTiles) return;

    const payload = selectedTiles.source === 'factory' ? {
      type: 'take_factory',
      factory_idx: selectedTiles.factory_idx,
      color: selectedTiles.color,
      line_idx: lineIdx
    } : {
      type: 'take_center',
      color: selectedTiles.color,
      line_idx: lineIdx
    };

    ws.current?.send(JSON.stringify(payload));
  };

  if (!inGame) {
    return (
      <div className="lobby">
        <motion.div 
          className="glass-card"
          initial={{ opacity: 0, y: 30 }}
          animate={{ opacity: 1, y: 0 }}
        >
          <h1>Digital Azul</h1>
          <p>Enter a room ID to start a game</p>
          <input 
            type="text" 
            value={roomId} 
            onChange={(e) => setRoomId(e.target.value)}
            placeholder="Room ID"
          />
          <button onClick={() => connect(roomId)}>Join Game</button>
        </motion.div>
      </div>
    );
  }

  return (
    <div className="game-container">
      <motion.h1 
        initial={{ opacity: 0 }} 
        animate={{ opacity: 1 }}
        style={{ textAlign: 'center', margin: '0 0 2rem 0', color: '#2c3e50', fontSize: '3rem' }}
      >
        Digital Azul
      </motion.h1>
      
      <div className="factories-container">
        {gameState.factories.map((factory: string[], fIdx: number) => (
          <motion.div 
            key={fIdx} 
            className="factory"
            initial={{ scale: 0 }}
            animate={{ scale: 1 }}
            transition={{ delay: fIdx * 0.1 }}
          >
            {factory.map((tile, tIdx) => (
              <motion.div 
                key={tIdx} 
                layoutId={`tile-${fIdx}-${tIdx}`}
                className={`tile ${tile} ${selectedTiles?.factory_idx === fIdx && selectedTiles?.color === tile ? 'selected' : ''}`}
                onClick={() => handleFactoryClick(fIdx, tile, factory.filter(t => t === tile))}
                whileHover={{ scale: 1.15 }}
                whileTap={{ scale: 0.9 }}
              />
            ))}
          </motion.div>
        ))}
      </div>

      <div className="center-pot">
        <AnimatePresence>
          {gameState.center_pot.map((tile: string, idx: number) => (
            <motion.div 
              key={`${tile}-${idx}`} 
              initial={{ opacity: 0, scale: 0 }}
              animate={{ opacity: 1, scale: 1 }}
              exit={{ opacity: 0, scale: 0 }}
              className={`tile ${tile} ${selectedTiles?.source === 'center' && selectedTiles?.color === tile ? 'selected' : ''}`}
              onClick={() => handleCenterClick(tile, gameState.center_pot.filter((t: string) => t === tile))}
            />
          ))}
        </AnimatePresence>
      </div>

      <div className="player-boards-container">
        {gameState.players.map((player: any, pIdx: number) => (
          <motion.div 
            key={pIdx} 
            className={`player-board ${gameState.current_player_idx === pIdx ? 'active' : ''}`}
            initial={{ x: pIdx === 0 ? -100 : 100, opacity: 0 }}
            animate={{ x: 0, opacity: 1 }}
          >
            <div className="score-display">
              {gameState.current_player_idx === pIdx && <span className="turn-indicator">▶ </span>}
              Player {pIdx + 1}: {player.score} pts
            </div>
            <div className="board-main">
              <div className="pattern-lines">
                {player.pattern_lines.map((line: string[], lIdx: number) => (
                  <div key={lIdx} className="pattern-line" onClick={() => pIdx === 0 && handleLineClick(lIdx)}>
                    {Array.from({ length: lIdx + 1 }).map((_, sIdx) => (
                      <div key={sIdx} className="slot">
                        {line[sIdx] && (
                          <motion.div 
                            layoutId={`player-${pIdx}-line-${lIdx}-slot-${sIdx}`}
                            className={`tile ${line[sIdx]}`} 
                          />
                        )}
                      </div>
                    ))}
                  </div>
                ))}
              </div>
              <div className="wall">
                {player.wall.map((row: any[], rIdx: number) => (
                  <div key={rIdx} className="wall-row">
                    {row.map((cell, cIdx) => (
                      <div key={cIdx} className={`wall-slot ${cell ? 'filled' : ''}`}>
                        {cell && <motion.div initial={{ scale: 0 }} animate={{ scale: 1 }} className={`tile ${cell}`} />}
                      </div>
                    ))}
                  </div>
                ))}
              </div>
            </div>
            <div className="floor-line" onClick={() => pIdx === 0 && handleLineClick(null)}>
              {player.floor_line.map((tile: string, idx: number) => (
                <motion.div key={idx} initial={{ y: -20, opacity: 0 }} animate={{ y: 0, opacity: 1 }} className={`tile ${tile}`} />
              ))}
            </div>
          </motion.div>
        ))}
      </div>
    </div>
  );
}

export default App;
