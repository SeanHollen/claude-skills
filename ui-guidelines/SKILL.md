---
name: ui-guidelines
description: Use for React, components, styling, CSS, Tailwind, frontend, UI, forms, buttons, layouts
tags: [project]
---

Follow these UI development guidelines for this project:

## 1. Framework & TypeScript

- Use React with TypeScript
- Write `.tsx` files only, never `.jsx`

Example:

```tsx
// ✓ CORRECT: UserProfile.tsx
interface UserProfileProps {
  name: string;
  age: number;
}

function UserProfile({ name, age }: UserProfileProps) {
  return (
    <div>
      {name}, {age}
    </div>
  );
}

// ✗ WRONG: UserProfile.jsx (no TypeScript)
```

## 2. JSX Text Content

Prefer template literals for text content: `<p>{`Hello`}</p>` not `<p>Hello</p>`

## 3. Complex Visualizations

- Use three.js for complex visualizations, animations, or games (even non-3D)

Example:

```tsx
import * as THREE from "three";

function DataVisualization() {
  useEffect(() => {
    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(75, width / height, 0.1, 1000);
    // ... three.js setup for interactive 2D data viz
  }, []);
}
```

## 3. Component Organization

- Split large components into smaller ones
- If you need section comments, create separate components instead
- Use custom hooks for complex logic
- **Don't put everything in App.tsx** - App.tsx should be a thin shell that composes other components

Example of WRONG approach:

```tsx
// ✗ WRONG: One giant component
function Dashboard() {
  return (
    <div>
      {/* Header section */}
      <div>...</div>

      {/* Sidebar section */}
      <div>...</div>

      {/* Main content section */}
      <div>...</div>
    </div>
  );
}
```

Example of CORRECT approach:

```tsx
// ✓ CORRECT: Split into separate components
function Dashboard() {
  return (
    <div>
      <DashboardHeader />
      <DashboardSidebar />
      <DashboardContent />
    </div>
  );
}

// Separate files:
// - DashboardHeader.tsx
// - DashboardSidebar.tsx
// - DashboardContent.tsx
```

Example of custom hooks:

```tsx
// ✓ CORRECT: Extract logic to custom hook
function useUserData(userId: string) {
  const [user, setUser] = useState(null);
  useEffect(() => {
    fetchUser(userId).then(setUser);
  }, [userId]);
  return user;
}

function UserProfile({ userId }: { userId: string }) {
  const user = useUserData(userId);
  return <div>{user?.name}</div>;
}
```

## 4. Styling - Inline or Tailwind

**Preferred**: Use Tailwind CSS for utility-first styling, or inline styles in JSX. Avoid separate CSS files or style objects.

Example of WRONG approaches:

```tsx
// ✗ WRONG: Separate CSS file
// styles.css
.button { background: blue; }

// ✗ WRONG: Style object at top of component
const styles = {
  button: { background: 'blue' }
};

function MyButton() {
  return <button className="button">Click</button>;
}
```

Example of CORRECT approach:

```tsx
// ✓ CORRECT: Inline styles in JSX
function MyButton() {
  return (
    <button
      style={{
        backgroundColor: "#1a73e8",
        color: "#fff",
        padding: "10px 20px",
        borderRadius: "8px",
        border: "none",
        cursor: "pointer",
      }}
    >
      Click
    </button>
  );
}
```

Exception - CSS file ONLY for pseudo-states:

```css
/* styles.css - ONLY for :hover, :focus, etc. */
.my-button:hover {
  background-color: #1557b0;
}
.my-button:focus {
  box-shadow: 0 0 0 3px rgba(26, 115, 232, 0.3);
}
```

## 5. Build System

- Use Vite with hot-reload enabled

Example `vite.config.ts`:

```ts
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  server: {
    hmr: true, // Hot module reload
  },
});
```

## 6. State Management & Data Fetching

- Use TanStack Query for data fetching

Example:

```tsx
import { useQuery } from "@tanstack/react-query";

function UserProfile({ userId }: { userId: string }) {
  const { data: user, isLoading } = useQuery({
    queryKey: ["user", userId],
    queryFn: () => fetchUser(userId),
  });

  if (isLoading) return <div>Loading...</div>;
  return <div>{user.name}</div>;
}
```

## 7. Performance - Pre-fetching & Optimistic Updates

Example of pre-fetching:

```tsx
// ✓ CORRECT: Parent pre-fetches data before user clicks
function Dashboard() {
  const queryClient = useQueryClient();

  return (
    <div>
      {tabs.map((tab) => (
        <button
          key={tab.id}
          onMouseEnter={() => {
            // Pre-fetch on hover
            queryClient.prefetchQuery({
              queryKey: ["tab", tab.id],
              queryFn: () => fetchTabData(tab.id),
            });
          }}
        >
          {tab.name}
        </button>
      ))}
    </div>
  );
}
```

Example of optimistic updates:

```tsx
// ✓ CORRECT: Optimistic update for fast writes
const mutation = useMutation({
  mutationFn: createTodo,
  onMutate: async (newTodo) => {
    // Cancel outgoing refetches
    await queryClient.cancelQueries({ queryKey: ["todos"] });

    // Snapshot previous value
    const previousTodos = queryClient.getQueryData(["todos"]);

    // Optimistically update UI
    queryClient.setQueryData(["todos"], (old) => [
      ...old,
      { ...newTodo, id: "temp", status: "uploading" },
    ]);

    return { previousTodos };
  },
  onError: (err, newTodo, context) => {
    // Rollback on error
    queryClient.setQueryData(["todos"], context.previousTodos);
  },
});
```

## 8. SPA Navigation

- Use React Router, no page reloads
- Use `useNavigate` for programmatic navigation
- Use `useParams` for route parameters
- Use `useSearchParams` for query strings

Example:

```tsx
import { Link, useNavigate, useParams, useSearchParams } from "react-router-dom";

function UserPage() {
  const navigate = useNavigate();
  const { userId } = useParams();
  const [searchParams] = useSearchParams();
  const tab = searchParams.get("tab");

  return (
    <nav>
      <Link to="/profile">Profile</Link>
      <button onClick={() => navigate("/settings")}>Settings</button>
    </nav>
  );
}
```

## 9. Code Formatting & Linting

- **REQUIRED**: Install Prettier and ESLint as dev dependencies
- Create `npm run prettier` and `npm run lint` commands
- **Run `npm run build` at the end of EVERY prompt completion**

Setup:

```bash
npm install --save-dev prettier eslint @eslint/js typescript-eslint eslint-plugin-react eslint-plugin-react-hooks
```

`package.json`:

```json
{
  "scripts": {
    "prettier": "prettier --write .",
    "prebuild": "prettier --write .",
    "lint": "eslint src/",
    "lint:fix": "eslint src/ --fix",
    "build": "vite build"
  }
}
```

**IMPORTANT**: Always run `npm run build` as the final step after completing any task.

## 10. Icons - Use react-icons, NOT Emojis

- For pictorial representations, use `react-icons` library
- Never use emoji characters in UI

Example of WRONG approach:

```tsx
// ✗ WRONG: Using emoji characters
function DeleteButton() {
  return <button>🗑️ Delete</button>;
}

function SuccessMessage() {
  return <div>✅ Success!</div>;
}
```

Example of CORRECT approach:

```tsx
// ✓ CORRECT: Using react-icons
import { FaTrash } from "react-icons/fa";
import { MdCheckCircle } from "react-icons/md";

function DeleteButton() {
  return (
    <button>
      <FaTrash style={{ marginRight: "8px" }} />
      Delete
    </button>
  );
}

function SuccessMessage() {
  return (
    <div>
      <MdCheckCircle style={{ color: "green", marginRight: "8px" }} />
      Success!
    </div>
  );
}
```

Common react-icons packages:

- `react-icons/fa` - Font Awesome
- `react-icons/md` - Material Design
- `react-icons/ai` - Ant Design
- `react-icons/hi` - Heroicons

## 11. Minimalist, Clean Styling

- Use minimalist, "clean" appearance
- Avoid excessive styling, unnecessary decorations, or visual clutter
- When unsure about styling decisions, ask the user

Examples of minimalist design:

```tsx
// ✓ CORRECT: Clean, minimal button
function MinimalButton() {
  return (
    <button
      style={{
        padding: "10px 20px",
        backgroundColor: "#fff",
        border: "1px solid #e0e0e0",
        borderRadius: "6px",
        cursor: "pointer",
        fontSize: "14px",
      }}
    >
      Submit
    </button>
  );
}

// ✗ WRONG: Over-styled, excessive decorations
function OverStyledButton() {
  return (
    <button
      style={{
        padding: "15px 30px",
        background: "linear-gradient(45deg, #ff6b6b, #4ecdc4)",
        border: "3px double gold",
        borderRadius: "25px",
        boxShadow:
          "0 8px 16px rgba(0,0,0,0.3), inset 0 0 20px rgba(255,255,255,0.5)",
        cursor: "pointer",
        fontSize: "18px",
        fontWeight: "bold",
        textTransform: "uppercase",
        letterSpacing: "2px",
        transform: "rotate(-2deg)",
      }}
    >
      ✨🎉 SUBMIT 🎉✨
    </button>
  );
}
```

Minimalist principles:

- Use simple color schemes (whites, grays, one accent color)
- Prefer subtle shadows over heavy ones
- Use consistent spacing and alignment
- Avoid gradients, patterns, and complex borders
- Keep typography simple and readable
- When in doubt, ask: "Is this element necessary?"

**If unsure whether styling is too much or too little, ask the user for feedback.**

## 12. Auto-Resizing Textarea Pattern

When creating chat interfaces or forms with textareas, implement auto-resize functionality using a custom hook.

### Complete Reproducible Example

**Step 1: Create the custom hook** (`src/hooks/useAutoResizeTextarea.ts`)

```tsx
import { useEffect, RefObject } from "react";

export function useAutoResizeTextarea(
  textareaRef: RefObject<HTMLTextAreaElement>,
  value: string,
  minHeight: number = 44,
  maxHeight: number = 200,
) {
  const resetToMinHeight = (textarea: HTMLTextAreaElement) => {
    textarea.style.setProperty("height", `${minHeight}px`, "important");
    textarea.style.setProperty("overflow", "hidden", "important");
  };

  useEffect(() => {
    const textarea = textareaRef.current;
    if (textarea) {
      resetToMinHeight(textarea);
    }
  }, [textareaRef, minHeight]);

  useEffect(() => {
    const textarea = textareaRef.current;
    if (!textarea) return;

    if (value === "") {
      resetToMinHeight(textarea);
      return;
    }

    resetToMinHeight(textarea);

    const threshold = minHeight + 2;
    if (textarea.scrollHeight > threshold) {
      const newHeight = Math.min(textarea.scrollHeight + 2, maxHeight);
      textarea.style.setProperty("height", `${newHeight}px`, "important");

      if (newHeight >= maxHeight) {
        textarea.style.setProperty("overflow", "auto", "important");
      }
    }
  }, [value, textareaRef, minHeight, maxHeight]);
}
```

**Step 2: Add CSS styles** (`styles.css`)

```css
.auto-resize-textarea {
  height: 44px !important;
  min-height: 44px !important;
}

.auto-resize-textarea:focus {
  border-color: #1a73e8;
  box-shadow: 0 0 0 1px #1a73e8;
}

.auto-resize-textarea::-webkit-scrollbar {
  display: none;
}
```

**Step 3: Use in your component**

```tsx
import { useRef, useState } from "react";
import { useAutoResizeTextarea } from "./hooks/useAutoResizeTextarea";

function ChatInput() {
  const [message, setMessage] = useState("");
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  useAutoResizeTextarea(textareaRef, message);

  const handleSubmit = () => {
    console.log("Sending:", message);
    setMessage("");
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSubmit();
    }
  };

  return (
    <div style={{ padding: "16px" }}>
      <textarea
        ref={textareaRef}
        className="auto-resize-textarea"
        placeholder="Type your message..."
        value={message}
        onChange={(e) => setMessage(e.target.value)}
        onKeyDown={handleKeyDown}
        style={{
          width: "100%",
          padding: "10px 12px",
          border: "1px solid #dadce0",
          borderRadius: "12px",
          fontFamily: "inherit",
          fontSize: "14px",
          resize: "none",
          outline: "none",
          transition: "border-color 0.2s",
          overflow: "hidden",
          overflowY: "hidden",
          scrollbarWidth: "none",
          height: "44px",
          maxHeight: "200px",
          lineHeight: "1.5",
          boxSizing: "border-box",
        }}
      />
    </div>
  );
}
```

**Why this pattern works:**

1. **`!important` in CSS and JS**: Overrides browser default height calculations
2. **`resetToMinHeight` helper**: Eliminates code duplication
3. **Scrollbar hiding**: Removes phantom scrollbar space that browsers reserve
4. **Early return on empty**: Prevents unnecessary calculations
5. **Threshold check**: Only grows when content actually overflows
6. **Max height with auto-scroll**: Enables scrolling when hitting 200px limit

**Common pitfalls to avoid:**

- ❌ Using `rows` attribute (conflicts with CSS height)
- ❌ Not using `!important` (browser defaults override inline styles)
- ❌ Forgetting to hide scrollbars (causes incorrect initial height)
- ❌ Not resetting height before recalculating (causes incorrect growth)

## 13. Avoid Inline Comments - Write Succinct Code

Write clear, self-explanatory code instead of adding inline comments. Code should be concise and easy to understand.

**WRONG approach:**

```tsx
function UserProfile({ userId }: { userId: string }) {
  const [user, setUser] = useState(null);

  useEffect(() => {
    // Fetch the user data from the API
    fetchUser(userId).then((data) => {
      // Update the user state with the fetched data
      setUser(data);
    });
  }, [userId]); // Re-run when userId changes

  // Check if user data exists
  if (!user) {
    // Return loading state
    return <div>Loading...</div>;
  }

  // Render the user profile
  return (
    <div>
      {/* Display user name */}
      <h1>{user.name}</h1>
      {/* Display user email */}
      <p>{user.email}</p>
    </div>
  );
}
```

**CORRECT approach:**

```tsx
function UserProfile({ userId }: { userId: string }) {
  const [user, setUser] = useState(null);

  useEffect(() => {
    fetchUser(userId).then(setUser);
  }, [userId]);

  if (!user) return <div>Loading...</div>;

  return (
    <div>
      <h1>{user.name}</h1>
      <p>{user.email}</p>
    </div>
  );
}
```

**When comments ARE acceptable:**

- Complex business logic that isn't obvious
- Workarounds for browser bugs
- Performance optimizations that look unusual

## 14. Environment Variables

Don't hardcode ports, API URLs, or configuration values. Use `.env` files.

```bash
# .env
VITE_API_URL=http://localhost:3000
VITE_WS_PORT=9876
```

```tsx
// Access in code (Vite prefix: VITE_)
const apiUrl = import.meta.env.VITE_API_URL;
```

Add `.env` to `.gitignore` and provide `.env.example` for reference.

## 15. Testing

Use Jest for unit tests and Playwright for e2e tests. Frontend unit tests can be harder to write than backend tests—make a best effort where applicable.

```bash
npm install --save-dev jest @types/jest playwright @playwright/test
```

For detailed TDD workflow, refer to the `tdd-workflow` skill.

## 16. Never Use `alert()`

Never use `alert()`, `confirm()`, or `prompt()`. Show errors and confirmations in the UI instead (inline messages, toasts, or modal components).

## 17. Number Inputs — Stop Scroll From Changing the Value

A focused `<input type="number">` increments/decrements when the user scrolls the page over it. Blur on wheel so the page scrolls instead:

```tsx
<input type="number" onWheel={(e) => e.currentTarget.blur()} ... />
```

Related niceties for the same inputs: `onFocus={(e) => e.currentTarget.select()}` so typing replaces the value instead of appending to it. Wrap both (plus empty-while-editing handling) in a shared `NumberField` so every number input behaves.

## 18. Confirm Destructive Actions

Every delete/remove action must open a confirmation popup before proceeding — never delete on a single click. Route them all through one shared confirmation component so every popup has the same size and style.

## 19. Mobile — Prevent Input-Focus Zoom

iOS Safari auto-zooms the viewport whenever a focused form control (`input`, `select`, `textarea`) has a `font-size` under **16px**. The fix is to guarantee ≥16px on mobile — do NOT reach for `<meta name="viewport" maximum-scale=1>` (it disables pinch-zoom and hurts accessibility).

Add a mobile media query and force it. The `!important` is required when controls set their font-size inline (inline styles otherwise win over the stylesheet):

```css
@media (max-width: 820px) {
  input,
  select,
  textarea {
    font-size: 16px !important;
  }
}
```

Match the breakpoint to the app's mobile threshold. Labels/spans don't need it — only the focusable control's font-size triggers the zoom.

Apply these guidelines with concrete examples to all UI work in this project.
