// Toggle company section based on role
function toggleCompany() {
  const role = $("#role").val();

  if (role === "employer") {
    $("#companySection").slideDown();
  } else {
    $("#companySection").slideUp();
 
    $("#company_name").val("").removeClass("is-valid is-invalid");
    $("#company_description").val("").removeClass("is-valid is-invalid");
 
    $("#company_name").siblings(".invalid-feedback").remove();
    $("#company_description").siblings(".invalid-feedback").remove();
  }
}

$(document).ready(function () {
  // Turn off browser HTML5 validation everywhere
  $("form").attr("novalidate", "novalidate");

  // Bind role dropdown change to toggleCompany
  $("#role").on("change", toggleCompany);

  // Run once on load (important!)
  toggleCompany();

 
  $.validator.addMethod("digitsOnly", function (value, element) {
    return this.optional(element) || /^[0-9]+$/.test(value);
  }, "Phone must contain digits only");

  $.validator.addMethod("strongPassword", function (value, element) {
    return this.optional(element) ||
      /^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[@$!%*?#&])[A-Za-z\d@$!%*?#&]{8,}$/.test(value);
  }, "Password must be strong");

  $.validator.addMethod("skillsFormat", function (value, element) {
    if (this.optional(element)) return true;
    return /^[a-zA-Z0-9\s]+(,\s*[a-zA-Z0-9\s]+)*$/.test(value);
  }, "Skills must be comma-separated");

  function bootstrapValidationOptions() {
    return {
      errorClass: "is-invalid",
      validClass: "is-valid",
      errorElement: "div",
      errorPlacement: function (error, element) {
        error.addClass("invalid-feedback");
        element.closest("div").append(error);
      },
      highlight: function (element) {
        $(element).addClass("is-invalid").removeClass("is-valid");
      },
      unhighlight: function (element) {
        $(element).removeClass("is-invalid").addClass("is-valid");
      }
    };
  }

  // -----------------------------
  // Register Form
  // -----------------------------
  $("#registerForm").validate($.extend(true, {
    rules: {
      name: {
        required: true,
        minlength: 3
      },
      email: {
        required: true,
        email: true
      },
      phone: {
        required: true,
        digitsOnly: true,
        minlength: 7,
        maxlength: 15
      },
      password: {
        required: true,
        strongPassword: true
      },
      confirm_password: {
        required: true,
        equalTo: "#password"
      },

      // Employer fields
      company_name: {
        required: function () {
          return $("#role").val() === "employer";
        },
        minlength: 2
      },
      company_description: {
        required: function () {
          return $("#role").val() === "employer";
        },
        minlength: 10
      }
    },

    messages: {
      name: {
        required: "Full name is required",
        minlength: "Name must be at least 3 characters"
      },
      email: {
        required: "Email is required",
        email: "Enter a valid email address"
      },
      phone: {
        required: "Phone number is required",
        digitsOnly: "Phone must contain digits only",
        minlength: "Phone must be at least 7 digits",
        maxlength: "Phone cannot exceed 15 digits"
      },
      password: {
        required: "Password is required",
        strongPassword: "Use 8+ chars with uppercase, lowercase, number & symbol"
      },
      confirm_password: {
        required: "Confirm your password",
        equalTo: "Passwords do not match"
      },

      // Employer fields messages
      company_name: {
        required: "Company name is required for employers",
        minlength: "Company name must be at least 2 characters"
      },
      company_description: {
        required: "Company description is required for employers",
        minlength: "Description must be at least 10 characters"
      }
    }
  }, bootstrapValidationOptions()));

  // -----------------------------
  // Login Form
  // -----------------------------
  $("#loginForm").validate($.extend(true, {
    rules: {
      email: {
        required: true,
        email: true
      },
      password: {
        required: true
      }
    },
    messages: {
      email: {
        required: "Email is required",
        email: "Enter a valid email"
      },
      password: {
        required: "Password is required"
      }
    }
  }, bootstrapValidationOptions()));

  // -----------------------------
// Add Job Form (blocks submit until valid)
// -----------------------------
$("#jobForm").validate($.extend(true, { 
  rules: {
    title: {
      required: true,
      minlength: 3
    },
    category: {
      required: true
    },
    type: {
      required: true
    },
    experience: {
      required: true
    },

    location: {
      required: true,
      minlength: 2
    },
    salary_min: {
      required: true,
      digits: true,
      min: 0
    },
    salary_max: {
      required: true,
      digits: true,
      min: function () {
        const minVal = parseInt($("input[name='salary_min']").val() || "0");
        return minVal;
      }
    },
    deadline: {
      required: true,
      date: true
    },
    description: {
      required: true,
      minlength: 30
    },
    skills: {
      required: true,
      skillsFormat: true
    },
    image: {
      extension: "jpg|jpeg|png|gif|webp"
    }
  },

  messages: {
    title: {
      required: "Job title is required",
      minlength: "Title must be at least 3 characters"
    },
    category: {
      required: "Category is required"
    },
    type: {
      required: "Job type is required"
    },
    experience: {
      required: "Experience level is required"
    },

    location: {
      required: "Location is required",
      minlength: "Location must be at least 2 characters"
    },
    salary_min: {
      required: "Minimum salary is required",
      digits: "Salary must be a number",
      min: "Salary cannot be negative"
    },
    salary_max: {
      required: "Maximum salary is required",
      digits: "Salary must be a number",
      min: "Maximum salary must be higher than minimum salary"
    },
    deadline: {
      required: "Deadline is required",
      date: "Enter a valid date"
    },
    description: {
      required: "Description is required",
      minlength: "Description must be at least 30 characters"
    },
    skills: {
      required: "Please add at least one skill",
      skillsFormat: "Example: Python, SQL, Flask"
    },
    image: {
      extension: "Upload png, jpg, jpeg, gif, or webp only"
    }
  }

}, bootstrapValidationOptions()));

});