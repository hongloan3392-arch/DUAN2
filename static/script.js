const fileInput=document.getElementById("file");
const original=document.getElementById("original");
const result=document.getElementById("result");
const empty=document.getElementById("empty");
const run=document.getElementById("run");
const reset=document.getElementById("reset");
const download=document.getElementById("download");
const status=document.getElementById("status");
const loading=document.getElementById("loading");
const strength=document.getElementById("strength");
const strengthValue=document.getElementById("strengthValue");
let file=null, style="digital_paint", rotation=0;

fileInput.addEventListener("change",()=>{
  file=fileInput.files[0];
  if(!file)return;
  if(file.size>12*1024*1024){
    status.textContent="Ảnh vượt quá 12 MB.";
    file=null;fileInput.value="";return;
  }
  original.src=URL.createObjectURL(file);
  result.style.display="none";empty.style.display="block";
  download.classList.add("disabled");
  status.textContent="Đã chọn: "+file.name;
});

document.querySelectorAll(".style").forEach(btn=>{
  btn.addEventListener("click",()=>{
    document.querySelectorAll(".style").forEach(x=>x.classList.remove("active"));
    btn.classList.add("active");
    style=btn.dataset.style;
  });
});

strength.addEventListener("input",()=>strengthValue.textContent=strength.value);

document.querySelectorAll("[data-rotate]").forEach(btn=>{
  btn.addEventListener("click",()=>{
    rotation=(rotation+Number(btn.dataset.rotate)+360)%360;
    original.style.transform=`rotate(${rotation}deg)`;
  });
});

run.addEventListener("click",async()=>{
  if(!file){status.textContent="Hãy chọn ảnh trước.";return;}
  const fd=new FormData();
  fd.append("image",file);
  fd.append("style",style);
  fd.append("strength",strength.value);
  fd.append("r",document.getElementById("r").value);
  fd.append("g",document.getElementById("g").value);
  fd.append("b",document.getElementById("b").value);
  fd.append("rotation",rotation);

  run.disabled=true;loading.style.display="block";status.textContent="Đang xử lý bằng Python…";
  try{
    const response=await fetch("/api/process",{method:"POST",body:fd});
    if(!response.ok){
      const data=await response.json().catch(()=>({}));
      throw new Error(data.error||"Không xử lý được ảnh.");
    }
    const url=URL.createObjectURL(await response.blob());
    result.src=url;result.style.display="block";empty.style.display="none";
    download.href=url;download.classList.remove("disabled");
    status.textContent="Hoàn thành! Hãy so sánh ảnh gốc và ảnh kết quả.";
  }catch(err){status.textContent=err.message;}
  finally{run.disabled=false;loading.style.display="none";}
});

reset.addEventListener("click",()=>{
  file=null;fileInput.value="";original.removeAttribute("src");result.removeAttribute("src");
  result.style.display="none";empty.style.display="block";download.classList.add("disabled");
  rotation=0;original.style.transform="none";status.textContent="Hãy chọn ảnh để bắt đầu.";
  ["r","g","b"].forEach(id=>document.getElementById(id).value=100);
  strength.value=65;strengthValue.textContent=65;
});
