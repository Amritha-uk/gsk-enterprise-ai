"use client";

import { useState } from "react";
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import Chip from "@mui/material/Chip";
import CircularProgress from "@mui/material/CircularProgress";
import Paper from "@mui/material/Paper";
import Stack from "@mui/material/Stack";
import TextField from "@mui/material/TextField";
import Typography from "@mui/material/Typography";
import SendIcon from "@mui/icons-material/Send";

import { ProtectedPage } from "@/components/layout/ProtectedPage";
import { useApi } from "@/lib/api/useApi";
import { ChatAnswerDto } from "@/types/api";

interface Turn {
  question: string;
  answer: ChatAnswerDto | null;
  loading: boolean;
}

function ChatContent() {
  const { call } = useApi();
  const [question, setQuestion] = useState("");
  const [turns, setTurns] = useState<Turn[]>([]);

  async function ask() {
    if (!question.trim()) return;
    const currentQuestion = question;
    setQuestion("");
    setTurns((prev) => [...prev, { question: currentQuestion, answer: null, loading: true }]);

    const answer = await call<ChatAnswerDto>("/api/v1/chat/ask", {
      method: "POST",
      body: JSON.stringify({ question: currentQuestion }),
    });

    setTurns((prev) =>
      prev.map((t) => (t.question === currentQuestion && t.loading ? { ...t, answer, loading: false } : t)),
    );
  }

  return (
    <>
      <Typography variant="h4" gutterBottom>
        AI Chat
      </Typography>
      <Typography color="text.secondary" sx={{ mb: 2 }}>
        Retrieval-grounded Q&A over the regulatory evidence index — every answer cites its sources.
      </Typography>
      <Stack spacing={2} sx={{ maxWidth: 800 }}>
        {turns.map((turn, i) => (
          <Box key={i}>
            <Paper sx={{ p: 2, bgcolor: "primary.main", color: "primary.contrastText", mb: 1 }}>
              {turn.question}
            </Paper>
            <Paper variant="outlined" sx={{ p: 2 }}>
              {turn.loading ? (
                <CircularProgress size={20} />
              ) : (
                <>
                  <Typography sx={{ whiteSpace: "pre-wrap" }}>{turn.answer?.answer}</Typography>
                  {turn.answer && turn.answer.citations.length > 0 && (
                    <Stack direction="row" spacing={1} sx={{ mt: 2 }} flexWrap="wrap">
                      {turn.answer.citations.map((c) => (
                        <Chip key={c.document_id} size="small" label={`${c.document_id} (${c.score.toFixed(2)})`} />
                      ))}
                    </Stack>
                  )}
                </>
              )}
            </Paper>
          </Box>
        ))}
        <Stack direction="row" spacing={1}>
          <TextField
            fullWidth
            placeholder="Ask about a regulatory precedent, guidance, or prior submission…"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && ask()}
          />
          <Button variant="contained" endIcon={<SendIcon />} onClick={ask}>
            Ask
          </Button>
        </Stack>
      </Stack>
    </>
  );
}

export default function ChatPage() {
  return (
    <ProtectedPage>
      <ChatContent />
    </ProtectedPage>
  );
}
