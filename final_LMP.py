"""
3D Interactive Library Management System (Streamlit UI)
-----------------------------------------------------
Upgrades the terminal-based Library Management System to a Streamlit web app
with an interactive 3D moving library scene (Three.js + CSS 3D offline fallback)
while keeping full compatibility with `library.json`.

Run with:
    pip install streamlit
    streamlit run library_app.py
"""

from datetime import datetime
import json
from pathlib import Path
import random
import string

import streamlit as st
import streamlit.components.v1 as components


# =============================================================================
# 1. Core Library Backend (Compatible with original library.json schema)
# =============================================================================
class Library:
    database = Path("library.json")

    def __init__(self):
        self.data = self.load_data()

    @classmethod
    def load_data(cls):
        default_data = {"books": [], "members": []}
        if cls.database.exists():
            content = cls.database.read_text(encoding="utf-8").strip()
            if content:
                loaded = json.loads(content)
                loaded.setdefault("books", [])
                loaded.setdefault("members", [])
                return loaded
        cls.database.write_text(
            json.dumps(default_data, indent=4), encoding="utf-8"
        )
        return default_data

    def save_data(self):
        self.database.write_text(
            json.dumps(self.data, indent=4, default=str), encoding="utf-8"
        )

    def gen_id(self, prefix="B"):
        existing_ids = {
            item["id"]
            for item in self.data["books"] + self.data["members"]
            if "id" in item
        }
        while True:
            random_id = "".join(
                random.choice(string.ascii_uppercase + string.digits)
                for _ in range(5)
            )
            candidate = f"{prefix}-{random_id}"
            if candidate not in existing_ids:
                return candidate

    def add_book(self, title: str, author: str, copies: int):
        title = title.strip()
        author = author.strip()
        if not title or not author:
            return False, "Book title and author are required."
        if copies < 1:
            return False, "Number of copies must be at least 1."

        book = {
            "id": self.gen_id("B"),
            "title": title,
            "author": author,
            "total_copies": int(copies),
            "available_copies": int(copies),
            "added_on": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }
        self.data["books"].append(book)
        self.save_data()
        return True, f"Book '{title}' added successfully (ID: {book['id']})."

    def add_member(self, name: str, email: str):
        name = name.strip()
        email = email.strip()
        if not name or not email:
            return False, "Member name and email are required."

        member = {
            "id": self.gen_id("M"),
            "name": name,
            "email": email,
            "borrowed": [],
        }
        self.data["members"].append(member)
        self.save_data()
        return True, f"Member '{name}' registered successfully (ID: {member['id']})."

    def borrow_book(self, member_id: str, book_id: str):
        member = next(
            (m for m in self.data["members"] if m["id"] == member_id), None
        )
        if not member:
            return False, f"Member ID '{member_id}' not found."

        book = next((b for b in self.data["books"] if b["id"] == book_id), None)
        if not book:
            return False, f"Book ID '{book_id}' not found."

        if book["available_copies"] <= 0:
            return False, f"Sorry, no copies of '{book['title']}' are currently available."

        borrow_entry = {
            "book_id": book["id"],
            "title": book["title"],
            "borrow_on": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }
        member["borrowed"].append(borrow_entry)
        book["available_copies"] -= 1
        self.save_data()
        return (
            True,
            f"'{book['title']}' borrowed by {member['name']} ({member['id']}).",
        )

    def return_book(self, member_id: str, borrow_index: int):
        member = next(
            (m for m in self.data["members"] if m["id"] == member_id), None
        )
        if not member:
            return False, f"Member ID '{member_id}' not found."

        if not member["borrowed"]:
            return False, "This member has no borrowed books."

        if borrow_index < 0 or borrow_index >= len(member["borrowed"]):
            return False, "Invalid book selection."

        selected = member["borrowed"].pop(borrow_index)
        book = next(
            (bk for bk in self.data["books"] if bk["id"] == selected["book_id"]),
            None,
        )
        if book and book["available_copies"] < book["total_copies"]:
            book["available_copies"] += 1

        self.save_data()
        return (
            True,
            f"Returned '{selected['title']}' from {member['name']}.",
        )

    def load_sample_data(self):
        sample_books = [
            ("The Midnight Library", "Matt Haig", 4),
            ("Atomic Habits", "James Clear", 5),
            ("Clean Code", "Robert C. Martin", 3),
            ("Dune", "Frank Herbert", 4),
            ("Sapiens", "Yuval Noah Harari", 3),
            ("The Pragmatic Programmer", "Andrew Hunt", 2),
            ("1984", "George Orwell", 5),
            ("Deep Work", "Cal Newport", 3),
            ("The Alchemist", "Paulo Coelho", 4),
            ("Designing Data-Intensive Apps", "Martin Kleppmann", 2),
        ]
        for title, author, copies in sample_books:
            self.add_book(title, author, copies)

        if not self.data["members"]:
            self.add_member("Aarav Sharma", "aarav@example.com")
            self.add_member("Priya Patel", "priya@example.com")


# =============================================================================
# 2. Interactive 3D Real Library Scene (Three.js + CSS 3D Offline Fallback)
# =============================================================================
def render_3d_library_scene(books, auto_tour=True):
    books_json = json.dumps(books).replace("</", "<\\/")
    auto_tour_js = "true" if auto_tour else "false"

    html_code = f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
      <meta charset="UTF-8" />
      <style>
        * {{ box-sizing: border-box; margin: 0; padding: 0; }}
        body {{
          overflow: hidden;
          background: radial-gradient(circle at 50% 25%, #2b1d14 0%, #120b07 100%);
          font-family: 'Segoe UI', system-ui, sans-serif;
          color: #f6ead7;
        }}
        #canvas-container {{
          width: 100%;
          height: 460px;
          position: relative;
          border-radius: 16px;
          overflow: hidden;
          box-shadow: inset 0 0 60px rgba(0, 0, 0, 0.7);
        }}
        .hud-top {{
          position: absolute;
          top: 14px;
          left: 16px;
          right: 16px;
          display: flex;
          justify-content: space-between;
          align-items: center;
          pointer-events: none;
          z-index: 10;
        }}
        .hud-pill {{
          background: rgba(24, 15, 10, 0.78);
          border: 1px solid rgba(218, 165, 92, 0.45);
          backdrop-filter: blur(8px);
          padding: 7px 14px;
          border-radius: 999px;
          font-size: 12.5px;
          letter-spacing: 0.3px;
          color: #f5deb3;
        }}
        #book-inspector {{
          position: absolute;
          bottom: 16px;
          left: 16px;
          max-width: 340px;
          background: rgba(20, 12, 8, 0.88);
          border: 1px solid rgba(230, 179, 102, 0.55);
          border-radius: 12px;
          padding: 12px 16px;
          backdrop-filter: blur(10px);
          z-index: 10;
          transition: opacity 0.25s ease, transform 0.25s ease;
        }}
        #book-inspector h4 {{
          color: #f8c973;
          font-size: 15px;
          margin-bottom: 4px;
        }}
        #book-inspector p {{
          font-size: 12.5px;
          color: #e6d5be;
          line-height: 1.45;
        }}
        .badge-ok {{ color: #7ee787; font-weight: 600; }}
        .badge-out {{ color: #ff7b72; font-weight: 600; }}

        /* Pure CSS 3D fallback if Three.js CDN is unreachable (offline mode) */
        #css-fallback {{
          display: none;
          width: 100%;
          height: 100%;
          perspective: 1000px;
          align-items: center;
          justify-content: center;
          flex-direction: column;
        }}
        .css-carousel {{
          width: 150px;
          height: 210px;
          position: relative;
          transform-style: preserve-3d;
          animation: spinShelf 22s linear infinite;
        }}
        .css-book {{
          position: absolute;
          inset: 0;
          border-radius: 6px 12px 12px 6px;
          padding: 16px 12px;
          display: flex;
          flex-direction: column;
          justify-content: space-between;
          border-left: 10px solid rgba(0, 0, 0, 0.35);
          box-shadow: 0 12px 28px rgba(0, 0, 0, 0.6);
          color: #fff8eb;
          font-size: 12px;
        }}
        @keyframes spinShelf {{
          from {{ transform: rotateY(0deg); }}
          to {{ transform: rotateY(360deg); }}
        }}
      </style>
      <script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>
    </head>
    <body>
      <div id="canvas-container">
        <div class="hud-top">
          <div class="hud-pill">🏛️ Interactive 3D Library Hall &bull; Drag to orbit &bull; Scroll to zoom</div>
          <div class="hud-pill">Click any 3D book to pull it off the shelf</div>
        </div>
        <div id="book-inspector">
          <h4>Explore the 3D Shelves</h4>
          <p>Drag to look around the library hall or click any glowing book on the wooden shelves to inspect its availability.</p>
        </div>
        <div id="css-fallback"></div>
      </div>

      <script>
        const BOOKS = {books_json};
        const AUTO_TOUR = {auto_tour_js};
        const container = document.getElementById("canvas-container");
        const inspector = document.getElementById("book-inspector");

        const SPINE_COLORS = [
          0x8c2d19, 0x1d4e89, 0x2a6f4e, 0x6b3fa0,
          0xb86b1b, 0x7f1d1d, 0x1e565c, 0x4a5568,
          0x9a3412, 0x3b4d2b
        ];

        function showInspector(book) {{
          const avail = book.available_copies > 0
            ? `<span class="badge-ok">${{book.available_copies}} / ${{book.total_copies}} Available</span>`
            : `<span class="badge-out">0 / ${{book.total_copies}} Checked Out</span>`;
          inspector.innerHTML = `
            <h4>${{book.title}}</h4>
            <p>
              <strong>Author:</strong> ${{book.author}}<br/>
              <strong>Book ID:</strong> ${{book.id}} &bull; ${{avail}}
            </p>
          `;
        }}

        function startCssFallback() {{
          const fb = document.getElementById("css-fallback");
          fb.style.display = "flex";
          const items = BOOKS.length ? BOOKS.slice(0, 8) : [
            {{ id: "DEMO", title: "Add books to fill shelves", author: "Library System", available_copies: 1, total_copies: 1 }}
          ];
          const step = 360 / items.length;
          const radius = Math.max(180, items.length * 36);
          const carousel = document.createElement("div");
          carousel.className = "css-carousel";
          items.forEach((b, idx) => {{
            const card = document.createElement("div");
            card.className = "css-book";
            const hex = "#" + SPINE_COLORS[idx % SPINE_COLORS.length].toString(16).padStart(6, "0");
            card.style.background = `linear-gradient(135deg, ${{hex}}, #1a120c)`;
            card.style.transform = `rotateY(${{idx * step}}deg) translateZ(${{radius}}px)`;
            card.innerHTML = `<div><strong>${{b.title}}</strong><br/><small>${{b.author}}</small></div><div>${{b.id}} (${{b.available_copies}}/${{b.total_copies}})</div>`;
            card.onclick = () => showInspector(b);
            carousel.appendChild(card);
          }});
          fb.appendChild(carousel);
        }}

        if (typeof THREE === "undefined") {{
          startCssFallback();
        }} else {{
          const scene = new THREE.Scene();
          scene.fog = new THREE.FogExp2(0x160e09, 0.048);

          const camera = new THREE.PerspectiveCamera(
            52,
            container.clientWidth / container.clientHeight,
            0.1,
            100
          );

          const renderer = new THREE.WebGLRenderer({{ antialias: true, alpha: true }});
          renderer.setSize(container.clientWidth, container.clientHeight);
          renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
          renderer.shadowMap.enabled = true;
          container.appendChild(renderer.domElement);

          // Warm Library Lighting
          const ambient = new THREE.AmbientLight(0xffe6c7, 0.65);
          scene.add(ambient);

          const chandelier1 = new THREE.PointLight(0xffb85c, 1.8, 28);
          chandelier1.position.set(0, 6.5, 2);
          chandelier1.castShadow = true;
          scene.add(chandelier1);

          const chandelier2 = new THREE.PointLight(0xffd28a, 1.2, 24);
          chandelier2.position.set(-5, 5.0, 4);
          scene.add(chandelier2);

          const rimLight = new THREE.DirectionalLight(0x8ecae6, 0.35);
          rimLight.position.set(6, 8, -4);
          scene.add(rimLight);

          // Polished Wooden Floor
          const floorGeo = new THREE.PlaneGeometry(34, 34);
          const floorMat = new THREE.MeshStandardMaterial({{
            color: 0x2c1b10,
            roughness: 0.55,
            metalness: 0.15
          }});
          const floor = new THREE.Mesh(floorGeo, floorMat);
          floor.rotation.x = -Math.PI / 2;
          floor.receiveShadow = true;
          scene.add(floor);

          // Subtle Rug under Center Table
          const rugGeo = new THREE.CylinderGeometry(2.7, 2.7, 0.03, 40);
          const rugMat = new THREE.MeshStandardMaterial({{ color: 0x6b1d1d, roughness: 0.9 }});
          const rug = new THREE.Mesh(rugGeo, rugMat);
          rug.position.set(0, 0.02, 0.9);
          scene.add(rug);

          // Center Reading Pedestal + Floating 3D Hero Book
          const tableTop = new THREE.Mesh(
            new THREE.CylinderGeometry(1.3, 1.3, 0.14, 32),
            new THREE.MeshStandardMaterial({{ color: 0x4b2c17, roughness: 0.45 }})
          );
          tableTop.position.set(0, 1.05, 0.9);
          tableTop.castShadow = true;
          scene.add(tableTop);

          const tableLeg = new THREE.Mesh(
            new THREE.CylinderGeometry(0.18, 0.32, 1.05, 16),
            new THREE.MeshStandardMaterial({{ color: 0x361e0f, roughness: 0.5 }})
          );
          tableLeg.position.set(0, 0.52, 0.9);
          scene.add(tableLeg);

          const heroBookGroup = new THREE.Group();
          const heroCover = new THREE.Mesh(
            new THREE.BoxGeometry(0.72, 0.12, 0.98),
            new THREE.MeshStandardMaterial({{ color: 0x9b2226, roughness: 0.35, metalness: 0.25 }})
          );
          const heroPages = new THREE.Mesh(
            new THREE.BoxGeometry(0.66, 0.08, 0.92),
            new THREE.MeshStandardMaterial({{ color: 0xf7ebd2, roughness: 0.7 }})
          );
          heroPages.position.x = 0.02;
          const heroGoldTrim = new THREE.Mesh(
            new THREE.BoxGeometry(0.74, 0.13, 0.08),
            new THREE.MeshStandardMaterial({{ color: 0xe9b949, roughness: 0.25, metalness: 0.75 }})
          );
          heroGoldTrim.position.z = 0.36;
          heroBookGroup.add(heroCover, heroPages, heroGoldTrim);
          heroBookGroup.position.set(0, 1.75, 0.9);
          scene.add(heroBookGroup);

          // Helper to build a 3D Wooden Bookshelf Unit
          const woodMat = new THREE.MeshStandardMaterial({{ color: 0x3f2414, roughness: 0.6 }});
          const backWoodMat = new THREE.MeshStandardMaterial({{ color: 0x26150b, roughness: 0.8 }});

          function buildBookshelf(x, z, rotY) {{
            const shelfGroup = new THREE.Group();
            const width = 4.6;
            const height = 4.6;
            const depth = 0.85;

            // Back panel
            const back = new THREE.Mesh(new THREE.BoxGeometry(width, height, 0.08), backWoodMat);
            back.position.set(0, height / 2, -depth / 2);
            shelfGroup.add(back);

            // Side panels
            [-width / 2, width / 2].forEach((sx) => {{
              const side = new THREE.Mesh(new THREE.BoxGeometry(0.14, height, depth), woodMat);
              side.position.set(sx, height / 2, 0);
              side.castShadow = true;
              shelfGroup.add(side);
            }});

            // 4 Horizontal shelves + top crown
            const shelfYs = [0.25, 1.35, 2.45, 3.55, 4.55];
            shelfYs.forEach((sy) => {{
              const plank = new THREE.Mesh(new THREE.BoxGeometry(width + 0.16, 0.12, depth + 0.06), woodMat);
              plank.position.set(0, sy, 0);
              plank.receiveShadow = true;
              shelfGroup.add(plank);
            }});

            shelfGroup.position.set(x, 0, z);
            shelfGroup.rotation.y = rotY;
            scene.add(shelfGroup);
            return shelfGroup;
          }}

          // Create 3 curved gallery bookshelves
          const shelves = [
            buildBookshelf(-4.6, -2.6, 0.36),
            buildBookshelf(0, -3.5, 0),
            buildBookshelf(4.6, -2.6, -0.36)
          ];

          // Populate 3D Books dynamically from library.json
          const interactiveBooks = [];
          const displayBooks = BOOKS.length ? BOOKS : [
            {{ id: "SAMPLE-1", title: "Your Library Awaits", author: "Add a Book in the Tab Below", available_copies: 1, total_copies: 1 }}
          ];

          // Fill shelves with real books + decorative filler books for a rich real-library feel
          const shelfLevels = [0.31, 1.41, 2.51, 3.61];
          let realIdx = 0;

          shelves.forEach((shelfGroup, sIdx) => {{
            shelfLevels.forEach((levelY, lIdx) => {{
              const slots = 11;
              for (let slot = 0; slot < slots; slot++) {{
                const xPos = -1.95 + slot * 0.39;
                const isReal = realIdx < displayBooks.length && ((slot + lIdx) % 2 === 0 || displayBooks.length > 20);
                const bookData = isReal ? displayBooks[realIdx++] : null;

                const bookH = bookData ? 0.78 + (realIdx % 3) * 0.07 : 0.62 + ((slot * 7 + lIdx) % 4) * 0.07;
                const bookW = bookData ? 0.24 : 0.18 + ((slot + sIdx) % 3) * 0.03;
                const bookD = 0.56;

                const colorHex = bookData
                  ? SPINE_COLORS[(realIdx - 1) % SPINE_COLORS.length]
                  : SPINE_COLORS[(slot + lIdx * 3 + sIdx * 5) % SPINE_COLORS.length];

                const isAvailable = bookData ? bookData.available_copies > 0 : true;
                const bookMat = new THREE.MeshStandardMaterial({{
                  color: colorHex,
                  roughness: bookData ? 0.35 : 0.65,
                  metalness: bookData ? 0.2 : 0.05,
                  emissive: bookData ? (isAvailable ? 0x2a1b05 : 0x330808) : 0x000000,
                  transparent: bookData && !isAvailable,
                  opacity: bookData && !isAvailable ? 0.48 : 1.0
                }});

                const mesh = new THREE.Mesh(new THREE.BoxGeometry(bookW, bookH, bookD), bookMat);
                mesh.position.set(xPos, levelY + bookH / 2, 0.02);
                mesh.castShadow = true;

                // Slight natural library tilt on occasional decorative books
                if (!bookData && slot === slots - 1) {{
                  mesh.rotation.z = 0.14;
                }}

                if (bookData) {{
                  // Golden spine band so real catalog books stand out
                  const band = new THREE.Mesh(
                    new THREE.BoxGeometry(bookW + 0.012, 0.07, bookD + 0.012),
                    new THREE.MeshStandardMaterial({{
                      color: isAvailable ? 0xf2c14e : 0xff6b6b,
                      metalness: 0.7,
                      roughness: 0.25
                    }})
                  );
                  band.position.y = bookH * 0.24;
                  mesh.add(band);

                  mesh.userData = {{
                    book: bookData,
                    baseZ: 0.02,
                    targetZ: 0.02,
                    pulled: false
                  }};
                  interactiveBooks.push(mesh);
                }}

                shelfGroup.add(mesh);
              }}
            }});
          }});

          // Floating Golden Dust Motes (Atmospheric Library Motion)
          const moteCount = 180;
          const motePositions = new Float32Array(moteCount * 3);
          for (let i = 0; i < moteCount; i++) {{
            motePositions[i * 3] = (Math.random() - 0.5) * 16;
            motePositions[i * 3 + 1] = Math.random() * 6 + 0.4;
            motePositions[i * 3 + 2] = (Math.random() - 0.5) * 12;
          }}
          const moteGeo = new THREE.BufferGeometry();
          moteGeo.setAttribute("position", new THREE.BufferAttribute(motePositions, 3));
          const moteMat = new THREE.PointsMaterial({{
            color: 0xffd78a,
            size: 0.06,
            transparent: true,
            opacity: 0.65
          }});
          const dustMotes = new THREE.Points(moteGeo, moteMat);
          scene.add(dustMotes);

          // Smooth Orbit Camera Controls (Mouse Drag + Wheel + Optional Auto-Tour)
          let theta = 0;
          let phi = 0.22;
          let radius = 8.4;
          let isDragging = false;
          let prevX = 0;
          let prevY = 0;
          let userInteracted = false;

          const dom = renderer.domElement;
          dom.addEventListener("pointerdown", (e) => {{
            isDragging = true;
            prevX = e.clientX;
            prevY = e.clientY;
          }});
          window.addEventListener("pointerup", () => {{ isDragging = false; }});
          window.addEventListener("pointermove", (e) => {{
            if (!isDragging) return;
            userInteracted = true;
            const dx = e.clientX - prevX;
            const dy = e.clientY - prevY;
            theta -= dx * 0.006;
            phi = Math.max(0.05, Math.min(0.85, phi + dy * 0.005));
            prevX = e.clientX;
            prevY = e.clientY;
          }});
          dom.addEventListener("wheel", (e) => {{
            e.preventDefault();
            radius = Math.max(4.5, Math.min(13.5, radius + e.deltaY * 0.005));
          }}, {{ passive: false }});

          // Click Raycasting to Pull 3D Books off the Shelf
          const raycaster = new THREE.Raycaster();
          const mouse = new THREE.Vector2();
          let selectedMesh = null;

          dom.addEventListener("click", (e) => {{
            const rect = dom.getBoundingClientRect();
            mouse.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
            mouse.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;
            raycaster.setFromCamera(mouse, camera);
            const hits = raycaster.intersectObjects(interactiveBooks, false);
            if (hits.length > 0) {{
              const hitMesh = hits[0].object;
              if (selectedMesh && selectedMesh !== hitMesh) {{
                selectedMesh.userData.pulled = false;
                selectedMesh.userData.targetZ = selectedMesh.userData.baseZ;
              }}
              hitMesh.userData.pulled = !hitMesh.userData.pulled;
              hitMesh.userData.targetZ = hitMesh.userData.pulled
                ? hitMesh.userData.baseZ + 0.55
                : hitMesh.userData.baseZ;
              selectedMesh = hitMesh.userData.pulled ? hitMesh : null;
              showInspector(hitMesh.userData.book);
            }}
          }});

          // Animation Loop
          const clock = new THREE.Clock();
          function animate() {{
            requestAnimationFrame(animate);
            const t = clock.getElapsedTime();

            if (AUTO_TOUR && !isDragging && !userInteracted) {{
              theta = Math.sin(t * 0.22) * 0.52;
              phi = 0.22 + Math.sin(t * 0.35) * 0.05;
            }}

            camera.position.x = Math.sin(theta) * Math.cos(phi) * radius;
            camera.position.y = 2.2 + Math.sin(phi) * radius * 0.65;
            camera.position.z = Math.cos(theta) * Math.cos(phi) * radius - 0.8;
            camera.lookAt(0, 2.0, -1.8);

            // Float & spin the centerpiece hero book
            heroBookGroup.position.y = 1.72 + Math.sin(t * 1.8) * 0.14;
            heroBookGroup.rotation.y = t * 0.7;
            heroBookGroup.rotation.z = Math.sin(t * 1.2) * 0.08;

            // Gentle drift for dust motes
            dustMotes.rotation.y = t * 0.04;
            dustMotes.position.y = Math.sin(t * 0.5) * 0.15;

            // Smooth pull-out animation for clicked books
            interactiveBooks.forEach((m) => {{
              m.position.z += (m.userData.targetZ - m.position.z) * 0.12;
            }});

            renderer.render(scene, camera);
          }}
          animate();

          window.addEventListener("resize", () => {{
            const w = container.clientWidth;
            const h = container.clientHeight;
            camera.aspect = w / h;
            camera.updateProjectionMatrix();
            renderer.setSize(w, h);
          }});
        }}
      </script>
    </body>
    </html>
    """
    components.html(html_code, height=470)


# =============================================================================
# 3. Custom 3D CSS Styling for Streamlit Cards & Theme
# =============================================================================
def inject_custom_3d_css():
    st.markdown(
        """
        <style>
        .stApp {
            background: linear-gradient(160deg, #160e0a 0%, #23160f 45%, #120b08 100%);
            color: #f6ead7;
        }
        h1, h2, h3, h4 {
            color: #f7c977 !important;
        }
        /* 3D Perspective Book Cards */
        .book-card-wrap {
            perspective: 1000px;
            margin-bottom: 18px;
        }
        .book-card-3d {
            background: linear-gradient(145deg, #2d1c12, #1c110b);
            border: 1px solid rgba(235, 184, 102, 0.35);
            border-left: 8px solid #d4943a;
            border-radius: 10px 14px 14px 10px;
            padding: 16px 18px;
            box-shadow: 0 10px 24px rgba(0, 0, 0, 0.45);
            transform-style: preserve-3d;
            transition: transform 0.32s cubic-bezier(0.22, 1, 0.36, 1), box-shadow 0.32s ease;
        }
        .book-card-3d:hover {
            transform: rotateY(-10deg) rotateX(4deg) translateY(-6px) scale(1.02);
            box-shadow: 12px 18px 34px rgba(0, 0, 0, 0.65);
            border-color: rgba(248, 201, 115, 0.75);
        }
        .book-title {
            font-size: 1.05rem;
            font-weight: 700;
            color: #fde3b4;
            margin-bottom: 4px;
        }
        .book-meta {
            font-size: 0.86rem;
            color: #cbb79d;
            margin-bottom: 10px;
        }
        .status-pill {
            display: inline-block;
            padding: 3px 10px;
            border-radius: 999px;
            font-size: 0.78rem;
            font-weight: 600;
        }
        .status-avail {
            background: rgba(46, 160, 67, 0.22);
            color: #7ee787;
            border: 1px solid rgba(126, 231, 135, 0.4);
        }
        .status-out {
            background: rgba(248, 81, 73, 0.22);
            color: #ff7b72;
            border: 1px solid rgba(255, 123, 114, 0.4);
        }
        /* Metric Cards */
        div[data-testid="stMetric"] {
            background: rgba(38, 24, 15, 0.82);
            border: 1px solid rgba(224, 173, 94, 0.35);
            border-radius: 12px;
            padding: 12px 16px;
            box-shadow: 0 6px 18px rgba(0, 0, 0, 0.35);
            transition: transform 0.25s ease;
        }
        div[data-testid="stMetric"]:hover {
            transform: translateY(-4px);
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


# =============================================================================
# 4. Streamlit App Entrypoint
# =============================================================================
def main():
    st.set_page_config(
        page_title="3D Library Management System",
        page_icon="📚",
        layout="wide",
    )
    inject_custom_3d_css()

    lib = Library()
    books = lib.data["books"]
    members = lib.data["members"]

    # Sidebar Controls
    with st.sidebar:
        st.title("🏛️ Library Controls")
        auto_tour = st.toggle("3D Auto-Tour Camera", value=True)
        show_3d_hall = st.toggle("Show 3D Library Hall", value=True)

        st.divider()
        st.caption("Database file: `library.json`")
        if st.button("✨ Load Sample Books & Members", use_container_width=True):
            lib.load_sample_data()
            st.success("Sample library data loaded!")
            st.rerun()

    # Header & Live Metrics
    st.title("📚 Grand 3D Library Management System")
    st.caption(
        "Interactive 3D bookshelves powered by your `library.json` database — "
        "add books, manage members, and borrow or return copies in real time."
    )

    total_titles = len(books)
    total_copies = sum(b["total_copies"] for b in books)
    available_copies = sum(b["available_copies"] for b in books)
    checked_out = total_copies - available_copies

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Book Titles", total_titles)
    c2.metric("Total Copies", total_copies)
    c3.metric("Available Copies", available_copies)
    c4.metric("Checked Out", checked_out)
    c5.metric("Members", len(members))

    # 3D Moving Library Hall Viewport
    if show_3d_hall:
        render_3d_library_scene(books, auto_tour=auto_tour)

    # Navigation Tabs covering all 6 CLI features
    tab_books, tab_add_book, tab_borrow, tab_return, tab_members, tab_add_member = (
        st.tabs(
            [
                "📚 Book Catalog",
                "➕ Add Book",
                "📖 Borrow Book",
                "↩️ Return Book",
                "👥 Members",
                "👤 Add Member",
            ]
        )
    )

    # --- TAB 1: List Books (3D Hover Cards + Search) ---
    with tab_books:
        search_q = st.text_input(
            "Search books by title, author, or ID",
            placeholder="e.g., Dune, James Clear, B-...",
        ).strip().lower()

        filtered_books = [
            b
            for b in books
            if not search_q
            or search_q in b["title"].lower()
            or search_q in b["author"].lower()
            or search_q in b["id"].lower()
        ]

        if not filtered_books:
            st.info(
                "No books found. Use the **Add Book** tab or click **Load Sample Books & Members** in the sidebar."
            )
        else:
            cols = st.columns(3)
            for idx, b in enumerate(filtered_books):
                avail = b["available_copies"]
                total = b["total_copies"]
                pill_cls = "status-avail" if avail > 0 else "status-out"
                pill_text = (
                    f"{avail} / {total} Available"
                    if avail > 0
                    else f"0 / {total} Checked Out"
                )
                with cols[idx % 3]:
                    st.markdown(
                        f"""
                        <div class="book-card-wrap">
                          <div class="book-card-3d">
                            <div class="book-title">{b['title']}</div>
                            <div class="book-meta">by {b['author']}<br/>ID: <code>{b['id']}</code> &bull; Added: {b.get('added_on', 'N/A')}</div>
                            <span class="status-pill {pill_cls}">{pill_text}</span>
                          </div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

    # --- TAB 2: Add Book ---
    with tab_add_book:
        st.subheader("Add a New Book to the 3D Shelves")
        with st.form("add_book_form", clear_on_submit=True):
            title = st.text_input("Book Title", placeholder="Enter book title")
            author = st.text_input("Author", placeholder="Enter book author")
            copies = st.number_input("Number of Copies", min_value=1, value=1, step=1)
            submitted = st.form_submit_button("Add Book", type="primary")
            if submitted:
                ok, msg = lib.add_book(title, author, int(copies))
                if ok:
                    st.success(msg)
                    st.rerun()
                else:
                    st.error(msg)

    # --- TAB 3: Borrow Book ---
    with tab_borrow:
        st.subheader("Borrow a Book")
        available_books = [b for b in books if b["available_copies"] > 0]

        if not members:
            st.warning("No members registered yet. Add a member first.")
        elif not available_books:
            st.warning("No available books right now. Add books or wait for returns.")
        else:
            member_options = {
                f"{m['name']} ({m['id']})": m["id"] for m in members
            }
            book_options = {
                f"{b['title']} — {b['author']} [{b['id']}] ({b['available_copies']} left)": b["id"]
                for b in available_books
            }

            with st.form("borrow_form"):
                selected_member_label = st.selectbox(
                    "Select Member", list(member_options.keys())
                )
                selected_book_label = st.selectbox(
                    "Select Available Book", list(book_options.keys())
                )
                borrow_btn = st.form_submit_button("Confirm Borrow", type="primary")
                if borrow_btn:
                    ok, msg = lib.borrow_book(
                        member_options[selected_member_label],
                        book_options[selected_book_label],
                    )
                    if ok:
                        st.success(msg)
                        st.rerun()
                    else:
                        st.error(msg)

    # --- TAB 4: Return Book ---
    with tab_return:
        st.subheader("Return a Borrowed Book")
        borrowers = [m for m in members if m.get("borrowed")]

        if not borrowers:
            st.info("No books are currently borrowed.")
        else:
            borrower_map = {
                f"{m['name']} ({m['id']}) — {len(m['borrowed'])} borrowed": m
                for m in borrowers
            }
            chosen_label = st.selectbox(
                "Select Member Returning a Book", list(borrower_map.keys())
            )
            chosen_member = borrower_map[chosen_label]

            borrowed_choices = {
                f"{i + 1}. {entry['title']} ({entry['book_id']}) — Borrowed on {entry['borrow_on']}": i
                for i, entry in enumerate(chosen_member["borrowed"])
            }
            chosen_book_label = st.selectbox(
                "Select Book to Return", list(borrowed_choices.keys())
            )

            if st.button("Return Selected Book", type="primary"):
                ok, msg = lib.return_book(
                    chosen_member["id"], borrowed_choices[chosen_book_label]
                )
                if ok:
                    st.success(msg)
                    st.rerun()
                else:
                    st.error(msg)

    # --- TAB 5: List Members ---
    with tab_members:
        st.subheader("Registered Members")
        if not members:
            st.info("No members registered yet.")
        else:
            for m in members:
                borrowed_list = m.get("borrowed", [])
                with st.expander(
                    f"👤 {m['name']}  |  ID: {m['id']}  |  {m['email']}  |  Borrowed: {len(borrowed_list)}",
                    expanded=bool(borrowed_list),
                ):
                    if not borrowed_list:
                        st.caption("No books currently borrowed.")
                    else:
                        for entry in borrowed_list:
                            st.write(
                                f"- **{entry['title']}** (`{entry['book_id']}`) — Borrowed on `{entry['borrow_on']}`"
                            )

    # --- TAB 6: Add Member ---
    with tab_add_member:
        st.subheader("Register a New Member")
        with st.form("add_member_form", clear_on_submit=True):
            name = st.text_input("Member Name", placeholder="Enter full name")
            email = st.text_input("Email Address", placeholder="member@example.com")
            add_mem_btn = st.form_submit_button("Register Member", type="primary")
            if add_mem_btn:
                ok, msg = lib.add_member(name, email)
                if ok:
                    st.success(msg)
                    st.rerun()
                else:
                    st.error(msg)


if __name__ == "__main__":
    main()