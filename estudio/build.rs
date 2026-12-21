fn main() {
    println!("cargo:rerun-if-changed=upscale.ico");
    println!("cargo:rerun-if-changed=icon.rc");
    if cfg!(target_env = "gnu") {
        let out = std::path::PathBuf::from(std::env::var_os("OUT_DIR").unwrap()).join("icon.o");
        assert!(std::process::Command::new("windres")
            .args(["-i", "icon.rc", "-O", "coff", "-o"])
            .arg(&out)
            .status()
            .unwrap()
            .success());
        println!("cargo:rustc-link-arg-bin=tucano={}", out.display());
    }
}
